"""Score archived and candidate SZD readings on the same frozen text regions.

Run with --reference, --candidates, --regions and --out. The region manifest
pins both inputs and binds explicit source-text offsets to a physical scan.
Reports contain counts, hashes and exclusions. Collated model output is a
reference for this comparison; a human review status grants no independence.
"""

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from evaluate import normalize_text
from freeze_confirmed_reference import (
    OBJECT,
    PROJECT,
    STATUSES,
    _file_hash,
    _write_snapshot,
)
from report_cer_confirmed import levenshtein

REGION_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}")
SELECTIONS = frozenset({"predeclared", "post_reading_exploratory"})
REASONS = frozenset({"unresolved_reading", "unresolved_alignment", "outside_scope"})
STREAMS = ("reference", "baseline", "candidate")


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _scan_key(row: dict) -> tuple[str, int]:
    object_id, scan = row["object_id"], row["scan"]
    if (
        not isinstance(object_id, str)
        or not OBJECT.fullmatch(object_id)
        or type(scan) is not int
        or scan < 1
    ):
        raise ValueError("Invalid SZD object ID or physical scan number")
    return object_id, scan


def _reference_index(snapshot: dict) -> dict:
    if (
        snapshot["format"] != "szd-confirmed-reference-v1"
        or snapshot["text_fields_included"] is not True
        or snapshot["normalization_sha256"]
        != _file_hash(Path(__file__).with_name("evaluate.py"))
    ):
        raise ValueError(
            "Create a current freeze with freeze_confirmed_reference.py --include-text"
        )
    index = {}
    for obj in snapshot["objects"]:
        if obj["review_status"] not in STATUSES:
            raise ValueError("Freeze contains an object without a human review status")
        for page in obj["pages"]:
            key = _scan_key({**page, "object_id": obj["object_id"]})
            if key in index:
                raise ValueError("Duplicate physical scan in reference freeze")
            index[key] = (obj["review_status"], page)
    return index


def _candidate_index(document: dict) -> dict:
    if document["format"] != "szd-region-candidates-v1":
        raise ValueError("Expected an image-bound candidate document")
    index = {}
    for case in document["readings"]:
        key = _scan_key(case)
        if key in index:
            raise ValueError("Duplicate physical scan in candidate output")
        if not isinstance(case["text"], str):
            raise ValueError("Candidate text must be a string")
        index[key] = case
    return index


def _span_text(text: str, span: object, *, allow_omission: bool) -> str:
    if span is None and allow_omission:
        return ""
    if (
        not isinstance(span, list)
        or len(span) != 2
        or any(type(offset) is not int for offset in span)
        or not 0 <= span[0] < span[1] <= len(text)
    ):
        raise ValueError("invalid_span")
    return normalize_text(text[span[0] : span[1]])


def _score_region(page: dict, candidate: dict, row: dict, used: list[list]) -> dict:
    spans = [row["spans"][stream] for stream in STREAMS]
    texts = (page["reference_text"], page["baseline_text"], candidate["text"])
    segments = [
        _span_text(text, span, allow_omission=stream != "reference")
        for text, span, stream in zip(texts, spans, STREAMS, strict=True)
    ]
    reference, baseline, proposed = segments
    if not reference:
        raise ValueError("empty_normalized_reference")
    for span, previous in zip(spans, used, strict=True):
        if span is not None and any(
            span[0] < end and start < span[1] for start, end in previous
        ):
            raise ValueError("overlapping_region_span")
    for span, previous in zip(spans, used, strict=True):
        if span is not None:
            previous.append(span)
    baseline_edits = levenshtein(reference, baseline)
    candidate_edits = levenshtein(reference, proposed)
    outcome = (
        "improved"
        if candidate_edits < baseline_edits
        else "worsened"
        if candidate_edits > baseline_edits
        else "unchanged"
    )
    return {
        "status": "scored",
        "reference_characters": len(reference),
        "baseline_character_edits": baseline_edits,
        "candidate_character_edits": candidate_edits,
        "outcome": outcome,
    }


def _assess(
    row: dict,
    key: tuple[str, int],
    references: dict,
    candidates: dict,
    image_hashes: dict,
    used: list[list],
) -> dict:
    if key not in references:
        return {"status": "excluded", "reason": "scan_outside_reference"}
    review_status, page = references[key]
    if page["baseline_origin"] != "archived_transcription_llm":
        return {"status": "excluded", "reason": "no_archived_baseline"}
    if page["image_binding"] != "aligned":
        return {"status": "excluded", "reason": "unaligned_frozen_image"}
    if "exclude" in row:
        reason = row["exclude"]
        if reason not in REASONS or "spans" in row:
            raise ValueError("invalid_exclusion")
        return {"status": "excluded", "reason": reason}
    if key not in candidates:
        raise ValueError("missing_candidate")
    if not (
        row["image_sha256"]
        and row["image_sha256"]
        == page["image_sha256"]
        == candidates[key]["image_sha256"]
    ):
        raise ValueError("conflicting_image_hash")
    if key not in image_hashes:
        try:
            image_hashes[key] = _file_hash(Path(page["local_image"]))
        except OSError:
            image_hashes[key] = None
    if image_hashes[key] is None:
        raise ValueError("local_image_unavailable")
    if row["image_sha256"] != image_hashes[key]:
        raise ValueError("local_image_changed_since_freeze")
    return {
        "reference_review_status": review_status,
        **_score_region(page, candidates[key], row, used),
    }


def _summary(rows: list[dict]) -> dict:
    scored = [row for row in rows if row["status"] == "scored"]
    chars = sum(row["reference_characters"] for row in scored)
    baseline = sum(row["baseline_character_edits"] for row in scored)
    candidate = sum(row["candidate_character_edits"] for row in scored)
    return {
        "requested_regions": len(rows),
        "requested_scans": len({_scan_key(row) for row in rows}),
        "scored_regions": len(scored),
        "scored_scans": len({_scan_key(row) for row in scored}),
        "excluded_regions": sum(row["status"] == "excluded" for row in rows),
        "invalid_regions": sum(row["status"] == "invalid" for row in rows),
        "reasons": dict(Counter(row["reason"] for row in rows if "reason" in row)),
        "outcomes": dict(Counter(row["outcome"] for row in scored)),
        "reference_characters": chars,
        "baseline_character_edits": baseline,
        "candidate_character_edits": candidate,
        "baseline_cer": baseline / chars if chars else None,
        "candidate_cer": candidate / chars if chars else None,
    }


def score(reference: Path, candidates: Path, regions: Path) -> dict:
    """Validate the frozen inputs and return text-free per-region comparisons."""
    reference_bytes = reference.read_bytes()
    candidate_bytes = candidates.read_bytes()
    region_bytes = regions.read_bytes()
    manifest = json.loads(region_bytes)
    hashes = {
        "reference_sha256": _digest(reference_bytes),
        "candidate_sha256": _digest(candidate_bytes),
    }
    if (
        manifest["format"] != "szd-region-alignment-v1"
        or manifest["region_selection"] not in SELECTIONS
    ):
        raise ValueError(
            "Expected a region alignment manifest with a declared selection stage"
        )
    if any(manifest[name] != value for name, value in hashes.items()):
        raise ValueError("Reference or candidate bytes differ from the region manifest")
    raw_regions = manifest["regions"]
    if not isinstance(raw_regions, list) or not raw_regions:
        raise ValueError("Select at least one physical scan region")
    frozen = _reference_index(json.loads(reference_bytes))
    proposals = _candidate_index(json.loads(candidate_bytes))
    plan = {}
    for region in raw_regions:
        key = _scan_key(region)
        identifier = region["region_id"]
        if not isinstance(identifier, str) or not REGION_ID.fullmatch(identifier):
            raise ValueError("Invalid region ID")
        region_key = (*key, identifier)
        if region_key in plan:
            raise ValueError("Duplicate region ID on the same physical scan")
        plan[region_key] = region
    rows = []
    used = defaultdict(lambda: [[], [], []])
    image_hashes = {}
    for (object_id, scan, region_id), region in sorted(plan.items()):
        key = (object_id, scan)
        try:
            outcome = _assess(region, key, frozen, proposals, image_hashes, used[key])
        except ValueError as exc:
            outcome = {"status": "invalid", "reason": str(exc)}
        except (KeyError, TypeError):
            outcome = {"status": "invalid", "reason": "incomplete_region_or_scan_data"}
        rows.append(
            {"object_id": object_id, "scan": scan, "region_id": region_id, **outcome}
        )
    return {
        "format": "szd-paired-region-score-v1",
        **hashes,
        "regions_sha256": _digest(region_bytes),
        "reference_kind": "human_collated_model_transcription",
        "historical_image_identity_verified": False,
        "region_selection": manifest["region_selection"],
        "summary": _summary(rows),
        "rows": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--candidates", required=True, type=Path)
    parser.add_argument("--regions", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        out = args.out.resolve()
        if out.is_relative_to(PROJECT) or out in {
            args.reference.resolve(),
            args.candidates.resolve(),
            args.regions.resolve(),
        }:
            raise ValueError(
                "Choose a local report path outside the repository and inputs"
            )
        report = score(args.reference, args.candidates, args.regions)
        state = _write_snapshot(out, report)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    summary = report["summary"]
    status = "WARNUNG" if summary["invalid_regions"] else "OK"
    print(
        f"{status}: {state}, {summary['scored_regions']}/{summary['requested_regions']} regions scored"
    )
    return 2 if summary["invalid_regions"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
