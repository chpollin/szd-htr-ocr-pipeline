"""Freeze locally inventoried, human-confirmed SZD HTR for facsimile evaluation.

The scan inventory resolves the canonical collection and result file. Refuse
changed source files and preserve confirmed text, archived model text, their
evaluation normalisation, and physical-image bindings. Selected pages without
a saved pre-edit string follow the confirmed-CER convention for unchanged text.
The local freeze does not grant a new approval. Approvals whose reviewer was not
recorded (`reviewer_recorded: false`) are left out.
"""

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile

from evaluate import normalize_text
from result_files import pages_without_open_query

PROJECT = Path(__file__).resolve().parents[1]
STATUSES = frozenset({"approved", "gt_verified"})
MODEL = re.compile(r"[A-Za-z0-9.-]+")
OBJECT = re.compile(r"o_szd\.[0-9]+")
COLLECTION = re.compile(r"[a-z]+")
IMAGE = re.compile(r"IMG[._]([1-9][0-9]*)\.jpg", re.IGNORECASE)


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file_hash(path: Path) -> str:
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
        return digest.hexdigest()


def _text(value: object, label: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{label} must contain text")
    return value


def _scan_number(value: object) -> int:
    if type(value) is not int or value < 1:
        raise ValueError(f"Invalid physical scan number: {value}")
    return value


def _unique_scans(rows: list[dict], number: str) -> dict[int, dict]:
    indexed = {}
    for row in rows:
        key = _scan_number(row[number])
        if key in indexed:
            raise ValueError(f"Duplicate scan number: {key}")
        indexed[key] = row
    return indexed


def _image_state(
    audit_scan: dict, number: int, object_id: str, backup: Path
) -> tuple[str | None, str | None, str]:
    location = audit_scan["image"]
    if location is None:
        return None, None, "missing"
    path = Path(location).resolve()
    marker = IMAGE.fullmatch(path.name)
    if (
        not path.is_relative_to(backup)
        or marker is None
        or int(marker[1]) != number
        or path.parent.name != "images"
        or path.parent.parent.name != object_id
    ):
        raise ValueError(f"Inventory image path disagrees with {object_id}/{number}")
    if not path.is_file():
        return str(path), None, "missing"
    flags = audit_scan["flags"]
    if not audit_scan["expected"]:
        binding = "not_in_source_sequence"
    elif "htr_source_image_binding_missing_or_mismatched" in flags:
        binding = "htr_binding_mismatch"
    else:
        binding = "aligned"
    return str(path), _file_hash(path), binding


def _page(
    page: dict, audit_scan: dict, object_id: str, backup: Path, include_text: bool
) -> dict:
    number = _scan_number(page["page"])
    label = f"{object_id}/{number}"
    raw_reference = page.get("transcription")
    reference = (
        "" if raw_reference is None else _text(raw_reference, f"{label} reference")
    )
    archived = "transcription_llm" in page
    baseline = (
        _text(page["transcription_llm"], f"{label} model output")
        if archived
        else reference
    )
    reference_normalized = normalize_text(reference)
    baseline_normalized = normalize_text(baseline)
    path, image_hash, binding = _image_state(audit_scan, number, object_id, backup)
    row = {
        "scan": number,
        "page_type": page.get("type"),
        "source_basis": audit_scan["source_basis"],
        "expected": audit_scan["expected"],
        "local_image": path,
        "image_sha256": image_hash,
        "image_binding": binding,
        "inventory_flags": audit_scan["flags"],
        "baseline_origin": "archived_transcription_llm"
        if archived
        else "assumed_unchanged_after_approval",
        "reference_sha256": _digest(reference.encode()),
        "baseline_sha256": _digest(baseline.encode()),
        "reference_normalized_sha256": _digest(reference_normalized.encode()),
        "baseline_normalized_sha256": _digest(baseline_normalized.encode()),
        "reference_characters": len(reference_normalized),
        "baseline_characters": len(baseline_normalized),
    }
    if include_text:
        row.update(
            reference_text=reference,
            baseline_text=baseline,
            reference_normalized=reference_normalized,
            baseline_normalized=baseline_normalized,
        )
    return row


def _freeze_object(
    obj: dict,
    inputs: dict[str, str],
    results: Path,
    backup: Path,
    include_text: bool,
) -> dict:
    object_id = obj["object_id"]
    collection = obj["collection"]
    model = obj["htr_recorded_model"]
    if not OBJECT.fullmatch(object_id) or not COLLECTION.fullmatch(collection):
        raise ValueError(f"Malformed inventory identity: {collection}/{object_id}")
    if not isinstance(model, str) or not MODEL.fullmatch(model):
        raise ValueError(f"Missing or invalid inventoried model for {object_id}")
    relative = Path(collection) / f"{object_id}_{model}.json"
    path = (results / relative).resolve()
    if not path.is_relative_to(results):
        raise ValueError(f"Source result escapes the results directory: {object_id}")
    raw = path.read_bytes()
    source_hash = _digest(raw)
    if inputs.get(str(path)) != source_hash:
        raise ValueError(f"Inventory hash disagrees with result file for {object_id}")
    result = json.loads(raw)
    status = obj["htr_recorded_review_status"]
    if (
        result["object_id"] != object_id
        or result["collection"] != collection
        or result["model"] != model
        or result["review"]["status"] != status
    ):
        raise ValueError(
            f"Inventoried result identity or review status changed for {object_id}"
        )
    pages = _unique_scans(result["result"]["pages"], "page")
    inventory_scans = _unique_scans(obj["scans"], "scan")
    if (
        sorted(pages) != obj["htr_scan_ids"]
        or not pages.keys() <= inventory_scans.keys()
    ):
        raise ValueError(
            f"Stored scan identifiers disagree with inventory for {object_id}"
        )
    settled = pages_without_open_query(result)
    return {
        "object_id": object_id,
        "collection": collection,
        "review_status": status,
        "model": model,
        "prompt_group": result.get("group"),
        "language": result.get("metadata", {}).get("language"),
        "result_path": relative.as_posix(),
        "result_sha256": source_hash,
        "inventory_flags": obj["flags"],
        "pages": [
            _page(page, inventory_scans[number], object_id, backup, include_text)
            for number, page in sorted(pages.items())
            if page in settled
        ],
    }


def freeze(
    inventory: Path, results: Path, backup: Path, include_text: bool = False
) -> dict:
    """Build the reference snapshot without writing source, image or review data."""
    data = inventory.read_bytes()
    source = json.loads(data)
    if source.get("format") != "szd-scan-inventory-v1":
        raise ValueError("Expected the output of audit_scan_inventory.py")
    objects = []
    seen = set()
    counts = Counter()
    status_counts: dict[str, Counter] = {
        status: Counter() for status in sorted(STATUSES)
    }
    for obj in sorted(source["objects"], key=lambda row: row["object_id"]):
        status = obj.get("htr_recorded_review_status")
        # An inventory without the field predates the marking, and the hash check
        # below refuses it for every result file that was marked since.
        if status not in STATUSES or obj.get("htr_reviewer_recorded") is False:
            continue
        object_id = obj["object_id"]
        if object_id in seen:
            raise ValueError(f"Duplicate confirmed object in inventory: {object_id}")
        seen.add(object_id)
        row = _freeze_object(
            obj,
            source["input_sha256"],
            results.resolve(),
            backup.resolve(),
            include_text,
        )
        objects.append(row)
        status_counts[status]["objects"] += 1
        for page in row["pages"]:
            summary = {
                "saved_scans": 1,
                "text_pages": int(page["reference_characters"] > 0),
                "reference_characters": page["reference_characters"],
                "aligned_text_pages": int(
                    page["reference_characters"] > 0
                    and page["image_binding"] == "aligned"
                ),
                "with_archived_baseline": int(
                    page["baseline_origin"] == "archived_transcription_llm"
                ),
            }
            counts.update(summary)
            status_counts[status].update(summary)
    if not objects:
        raise ValueError("Inventory contains no approved or gt_verified SZD results")
    return {
        "format": "szd-confirmed-reference-v1",
        "inventory_sha256": _digest(data),
        "normalization": "pipeline/evaluate.py:normalize_text",
        "normalization_sha256": _file_hash(Path(__file__).with_name("evaluate.py")),
        "text_fields_included": include_text,
        "reference_provenance": "Model transcription collated by a person, with the existing project review status.",
        "baseline_rule": "Use transcription_llm when archived. Otherwise reuse unchanged approved transcription as in report_cer_confirmed.py, explicitly tagged as an assumption.",
        "summary": {
            "objects": len(objects),
            **counts,
            "by_review_status": status_counts,
        },
        "objects": objects,
    }


def _write_snapshot(out: Path, snapshot: dict) -> str:
    payload = (
        json.dumps(snapshot, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode()
    if out.exists():
        if out.read_bytes() == payload:
            return "unchanged"
        raise ValueError(f"Snapshot already exists with different bytes: {out}")
    temporary: Path | None = None
    try:
        with NamedTemporaryFile(dir=out.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
        try:
            out.hardlink_to(temporary)
        except FileExistsError:
            if out.read_bytes() == payload:
                return "unchanged"
            raise ValueError(f"Snapshot path was taken concurrently: {out}") from None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return "written"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--inventory", required=True, type=Path)
    parser.add_argument("--results", type=Path, default=PROJECT / "results")
    parser.add_argument(
        "--backup",
        type=Path,
        default=Path.home() / "Documents/PROJECTS/szd-backup/data",
    )
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--include-text",
        action="store_true",
        help="Include research text in local output.",
    )
    args = parser.parse_args()
    try:
        out = args.out.resolve()
        if out == args.inventory.resolve() or any(
            out.is_relative_to(root.resolve())
            for root in (PROJECT, args.results, args.backup)
        ):
            raise ValueError(
                "Choose an output file in a local working directory outside the inputs and repository"
            )
        snapshot = freeze(args.inventory, args.results, args.backup, args.include_text)
        state = _write_snapshot(out, snapshot)
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {state} {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
