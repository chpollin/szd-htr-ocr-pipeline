"""Audit SZD scan coverage and materialise a deterministic review worklist.

Compare physical METS and backup image IDs before examining saved HTR, Page-JSON
and TEI. The source-to-result hierarchy follows knowledge/data.md and recorded
review states follow knowledge/governance.md. Eligibility for a visual review is
technical. Recorded labels and automated flags carry no new editorial judgement.

Run python pipeline/audit_scan_inventory.py --output PATH [--tei-schema PATH].
The report includes exact hashes of XML/JSON inputs and selected local images.
This offline script reads process environment only and leaves source files intact.
"""

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lxml import etree
from quality_signals import UNTRANSCRIBED_PREFIXES
from reviewer import reviewer_recorded
from tei_context import list_tei_objects

PROJECT = Path(__file__).resolve().parents[1]
# Match config.COLLECTIONS without importing config, which loads .env.
SOURCES = (
    ("lebensdokumente", "lebensdokumente", "szd_lebensdokumente_tei.xml"),
    ("werke", "facsimiles", "szd_werke_tei.xml"),
    ("aufsatzablage", "aufsatz", "szd_aufsatzablage_tei.xml"),
    ("korrespondenzen", "korrespondenzen", "szd_korrespondenzen_tei.xml"),
    ("autographen", "autographen", "szd_autographen_tei.xml"),
)
PID = re.compile(r"o_szd\.[0-9]+")
MODEL_FILE = re.compile(r"(o_szd\.[0-9]+)_(.+)\.json")
IMAGE = re.compile(r"(?:^|/)IMG[._]([1-9][0-9]*)(?:\.jpg)?$", re.IGNORECASE)
METS = "{http://www.loc.gov/METS/}"
TEI = "{http://www.tei-c.org/ns/1.0}"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
NONCONTENT_TYPES = frozenset({"blank", "color_chart"})


@dataclass(frozen=True)
class SourceObject:
    collection: str
    object_id: str
    path: Path | None
    backup_listings: tuple[str, ...]


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _image_number(value: str | None) -> int | None:
    match = IMAGE.search(value or "")
    return int(match[1]) if match else None


def _read(path: Path, inputs: dict[str, str]) -> bytes:
    data = path.read_bytes()
    inputs[os.fspath(path)] = _sha(data)
    return data


def _xml(data: bytes) -> etree._Element:
    parser = etree.XMLParser(no_network=True, resolve_entities=False, recover=False)
    node = etree.fromstring(data, parser)
    if node.getroottree().docinfo.doctype:
        raise ValueError("DOCTYPE is outside the audit input contract")
    return node


def _inventory(
    backup: Path, catalogues: Path, inputs: dict[str, str], errors: list[dict]
) -> tuple[list[SourceObject], list[str]]:
    """Include catalogue IDs outside the backup and preserve unassigned scan denominators."""
    ownership: dict[str, str] = {}
    listings: dict[str, dict[str, Path]] = defaultdict(dict)
    for collection, folder, catalogue in SOURCES:
        source = catalogues / catalogue
        try:
            catalogue_data = _read(source, inputs)
            _xml(catalogue_data)
            for pid in list_tei_objects(source):
                ownership.setdefault(pid.replace(":", "_"), collection)
            if _sha(source.read_bytes()) != inputs[os.fspath(source)]:
                raise ValueError("catalogue changed while being audited")
        except (OSError, ValueError, etree.XMLSyntaxError) as error:
            errors.append(
                {"layer": "catalogue", "path": str(source), "error": str(error)}
            )
        directory = backup / folder
        try:
            children = sorted(directory.iterdir())
        except OSError as error:
            errors.append(
                {"layer": "backup", "path": str(directory), "error": str(error)}
            )
            continue
        for path in children:
            if path.is_dir() and PID.fullmatch(path.name):
                listings[path.name][collection] = path

    objects = []
    for object_id in sorted(ownership.keys() | listings.keys()):
        copies = listings.get(object_id, {})
        collection = ownership.get(object_id) or next(iter(copies))
        objects.append(
            SourceObject(collection, object_id, copies.get(collection), tuple(copies))
        )
    return objects, sorted(ownership.keys() - listings.keys())


def _physical_source(
    obj: SourceObject, inputs: dict[str, str], errors: list[dict]
) -> tuple[list[int], dict[int, Path], list[str], str]:
    if obj.path is None:
        return [], {}, ["canonical_backup_missing"], "unknown"

    issues = []
    images: dict[int, Path] = {}
    directory = obj.path / "images"
    try:
        for image in sorted(directory.iterdir()):
            page = _image_number(image.name)
            if page is None or not image.is_file() or image.stat().st_size == 0:
                issues.append(f"unexpected_or_empty_image_entry:{image.name}")
                continue
            if page in images:
                issues.append(f"duplicate_local_image_id:{page}")
            else:
                images[page] = image
    except OSError as error:
        errors.append({"layer": "images", "path": str(directory), "error": str(error)})
        issues.append("image_directory_unreadable")

    mets_path = obj.path / "mets.xml"
    expected = []
    try:
        root = _xml(_read(mets_path, inputs))
        for structure in root.findall(f"{METS}structMap"):
            if structure.get("TYPE", "").upper() != "PHYSICAL":
                continue
            for pointer in structure.iter(f"{METS}fptr"):
                number = _image_number(pointer.get("FILEID"))
                if number is not None:
                    expected.append(number)
        if not expected or len(set(expected)) != len(expected):
            raise ValueError("PHYSICAL METS has no unique image-ID sequence")
    except (OSError, ValueError, etree.XMLSyntaxError) as error:
        errors.append({"layer": "mets", "path": str(mets_path), "error": str(error)})
        issues.append("mets_expected_scans_unknown")
        return (
            sorted(images),
            images,
            issues,
            "local_images_only" if images else "unknown",
        )
    return expected, images, issues, "mets"


def _json(path: Path, inputs: dict[str, str], errors: list[dict]) -> dict | None:
    if not path.exists():
        return None
    try:
        payload = json.loads(_read(path, inputs))
        if not isinstance(payload, dict):
            raise ValueError("JSON object expected")
        return payload
    except (OSError, ValueError) as error:
        errors.append({"layer": "json", "path": str(path), "error": str(error)})
        return None


def _indexed_pages(data: Any, flags: list[str], layer: str) -> dict[int, dict]:
    if not isinstance(data, list):
        flags.append(f"{layer}_pages_unavailable")
        return {}
    indexed = {}
    for entry in data:
        if (
            not isinstance(entry, dict)
            or type(entry.get("page")) is not int
            or entry["page"] < 1
        ):
            flags.append(f"{layer}_invalid_page_id")
            continue
        number = entry["page"]
        if number in indexed:
            flags.append(f"{layer}_duplicate_page_id")
            continue
        indexed[number] = entry
    return indexed


def _record(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _recorded_review(data: dict | None) -> str | None:
    review = (data or {}).get("review")
    if isinstance(review, dict) and isinstance(review.get("status"), str):
        return review["status"]
    return None


def _tei_pages(
    path: Path, schema: etree.RelaxNG | None, inputs: dict[str, str], errors: list[dict]
) -> dict | None:
    if not path.exists():
        return None
    try:
        root = _xml(_read(path, inputs))
        if root.tag != f"{TEI}TEI":
            raise ValueError("TEI document root expected")
        body = root.find(f"{TEI}text/{TEI}body")
        if body is None:
            raise ValueError("TEI body absent")
    except (OSError, ValueError, etree.XMLSyntaxError) as error:
        errors.append({"layer": "tei", "path": str(path), "error": str(error)})
        return None

    ids = {node.get(XML_ID): node for node in root.iter() if node.get(XML_ID)}
    row = {
        "schema_valid": schema.validate(root) if schema is not None else None,
        "broken_local_pointers": Counter(),
        "pages": {},
        "page_breaks_without_numeric_n": 0,
        "duplicate_page_numbers": [],
        "revision_events": len(
            root.findall(f"{TEI}teiHeader/{TEI}revisionDesc//{TEI}change")
        ),
    }
    for node in root.iter():
        for attribute in ("facs", "resp", "change", "who"):
            for value in node.get(attribute, "").split():
                if value.startswith("#") and value[1:] not in ids:
                    row["broken_local_pointers"][attribute] += 1
    for page_break in body.iter(f"{TEI}pb"):
        number = page_break.get("n", "")
        if not number.isascii() or not number.isdecimal() or int(number) < 1:
            row["page_breaks_without_numeric_n"] += 1
            continue
        page = int(number)
        if page in row["pages"]:
            row["duplicate_page_numbers"].append(page)
            continue
        target = ids.get(page_break.get("facs", "").removeprefix("#"))
        graphic = (
            target.find(f"{TEI}graphic")
            if target is not None and target.tag == f"{TEI}surface"
            else None
        )
        row["pages"][page] = (
            _image_number(graphic.get("url")) if graphic is not None else None
        )
    return row


def _model_page_flags(raw: dict, indices: dict[int, dict]) -> dict[int, set[str]]:
    flags: dict[int, set[str]] = defaultdict(set)
    signal = raw.get("quality_signals")
    if not isinstance(signal, dict):
        return flags
    # Persisted signal positions are zero-based source array offsets.
    pages = _record(raw.get("result")).get("pages", [])
    if not isinstance(pages, list):
        return flags
    for key, flag in (
        ("page_length_anomalies", "htr_short_page"),
        ("untranscribed_pages", "htr_placeholder"),
    ):
        offsets = signal.get(key)
        if not isinstance(offsets, list):
            continue
        for offset in offsets:
            if (
                type(offset) is int
                and 0 <= offset < len(pages)
                and isinstance(pages[offset], dict)
            ):
                number = pages[offset].get("page")
                if type(number) is int and number in indices:
                    flags[number].add(flag)
    return flags


def _scan_record(
    number: int,
    expected: bool,
    inventory: str,
    image: Path | None,
    raw: dict | None,
    page: dict | None,
    physical_input: int | None,
    tei: dict[str, dict | None],
    model_flags: set[str],
) -> dict:
    flags = set(model_flags)
    reading = (raw or {}).get("transcription")
    if raw is not None and not isinstance(reading, str):
        flags.add("htr_invalid_transcription_value")
    reading = reading if isinstance(reading, str) else ""
    note = (raw or {}).get("notes")
    if not expected:
        flags.add("scan_outside_expected_sequence")
    if image is None:
        flags.add("source_image_missing")
    if raw is None:
        flags.add("htr_page_missing")
    elif isinstance(note, str) and note.startswith(UNTRANSCRIBED_PREFIXES):
        flags.add("htr_placeholder")
    elif raw.get("type") not in NONCONTENT_TYPES and not reading.strip():
        flags.add("htr_empty_content")
    if physical_input != number and raw is not None:
        flags.add("htr_source_image_binding_missing_or_mismatched")
    if page is None:
        flags.add("page_json_page_missing")
    for name, layer in tei.items():
        if layer is None or number not in layer["pages"]:
            flags.add(f"{name}_page_missing")
        elif layer["pages"][number] != number:
            flags.add(f"{name}_facsimile_binding_missing_or_mismatched")
    if "[?]" in reading:
        flags.add("htr_uncertainty_marker")
    return {
        "scan": number,
        "expected": expected,
        "source_basis": inventory,
        "image": os.fspath(image) if image is not None else None,
        "htr_page_present": raw is not None,
        "htr_type": (raw or {}).get("type"),
        "htr_text_present": bool(reading.strip()),
        "htr_uncertainty_marker": "[?]" in reading,
        "page_json_present": page is not None,
        "page_json_regions": len(page["regions"])
        if page and isinstance(page.get("regions"), list)
        else 0,
        "tei_images_by_artifact": {
            name: layer["pages"].get(number) if layer else None
            for name, layer in tei.items()
        },
        "flags": sorted(flags),
    }


def _audit_object(
    obj: SourceObject,
    results: Path,
    model: str,
    schema: etree.RelaxNG | None,
    inputs: dict[str, str],
    errors: list[dict],
    available_models: list[str],
) -> dict:
    expected, images, flags, source_basis = _physical_source(obj, inputs, errors)
    directory = results / obj.collection
    raw_path = directory / f"{obj.object_id}_{model}.json"
    page_path = directory / f"{obj.object_id}_page.json"
    raw, page_json = _json(raw_path, inputs, errors), _json(page_path, inputs, errors)
    if raw is None:
        flags.append("htr_artifact_missing_or_unreadable")
    if page_json is None:
        flags.append("page_json_missing_or_unreadable")
    if raw and (
        raw.get("object_id") != obj.object_id or raw.get("collection") != obj.collection
    ):
        flags.append("htr_object_or_collection_mismatch")
    if page_json and (
        _record(page_json.get("source")).get("id") != obj.object_id
        or _record(page_json.get("source")).get("collection") != obj.collection
    ):
        flags.append("page_json_object_or_collection_mismatch")
    raw_pages = (
        _indexed_pages(_record(raw.get("result")).get("pages"), flags, "htr")
        if raw
        else {}
    )
    page_entries = (
        _indexed_pages(page_json.get("pages"), flags, "page_json") if page_json else {}
    )
    refs = _record((raw or {}).get("metadata")).get("images")
    refs = refs if isinstance(refs, list) else []
    input_sequence = [
        _image_number(ref) if isinstance(ref, str) else None for ref in refs
    ]
    if raw and input_sequence != expected:
        flags.append("htr_input_sequence_differs_from_source")
    page_json_refs = _record((page_json or {}).get("source")).get("images")
    page_json_refs = page_json_refs if isinstance(page_json_refs, list) else []
    if (
        page_json
        and [
            _image_number(ref) if isinstance(ref, str) else None
            for ref in page_json_refs
        ]
        != expected
    ):
        flags.append("page_json_input_sequence_differs_from_source")

    layers = {}
    for label, ending in (("tei", ".tei.xml"), ("tei_enriched", ".enriched.tei.xml")):
        path = directory / f"{obj.object_id}{ending}"
        layers[label] = _tei_pages(path, schema, inputs, errors)
        if layers[label] is None:
            flags.append(f"{label}_artifact_missing_or_unreadable")
        elif layers[label]["schema_valid"] is False:
            flags.append(f"{label}_schema_invalid")
        if layers[label] is not None and layers[label]["broken_local_pointers"]:
            flags.append(f"{label}_broken_local_pointers")
    physical_inputs = dict(zip(expected, input_sequence, strict=False))
    all_scans = set(expected) | images.keys() | raw_pages.keys() | page_entries.keys()
    for layer in layers.values():
        if layer is not None:
            all_scans.update(layer["pages"])

    signals = _record((raw or {}).get("quality_signals"))
    page_flags = _model_page_flags(raw or {}, raw_pages)
    row = {
        "object_id": obj.object_id,
        "collection": obj.collection,
        "backup_listings": obj.backup_listings,
        "source_basis": source_basis,
        "expected_scan_sequence": expected,
        "local_scan_ids": sorted(images),
        "htr_scan_ids": sorted(raw_pages),
        "page_json_scan_ids": sorted(page_entries),
        "htr_requested_model": model,
        "htr_recorded_model": (raw or {}).get("model"),
        "htr_available_models": available_models,
        "htr_recorded_transcription_status": signals.get("transcription_status"),
        "htr_reported_needs_review": signals.get("needs_review"),
        "htr_reported_review_reasons": signals.get("needs_review_reasons"),
        "htr_recorded_review_status": _recorded_review(raw),
        "htr_reviewer_recorded": reviewer_recorded((raw or {}).get("review")),
        "page_json_recorded_review_status": _recorded_review(page_json),
        "tei_artifacts": layers,
        "flags": sorted(set(flags)),
        "scans": [
            _scan_record(
                number,
                number in expected,
                source_basis,
                images.get(number),
                raw_pages.get(number),
                page_entries.get(number),
                physical_inputs.get(number),
                layers,
                page_flags[number],
            )
            for number in sorted(all_scans)
        ],
    }
    return row


def _review_sample(
    objects: list[dict], per_stratum: int, errors: list[dict]
) -> tuple[list[dict], dict[str, int]]:
    strata = defaultdict(list)
    for obj in objects:
        if (
            obj["source_basis"] != "mets"
            or obj.get("htr_reported_needs_review") is not False
            or any(flag.startswith("htr_") for flag in obj["flags"])
        ):
            continue
        for page in obj["scans"]:
            if not page["expected"] or any(
                flag.startswith(("htr_", "source_")) for flag in page["flags"]
            ):
                continue
            kind = "noncontent" if page["htr_type"] in NONCONTENT_TYPES else "content"
            key = f"{obj['collection']}/{kind}"
            marker = f"szd-unflagged-v1/{obj['object_id']}/{page['scan']}"
            strata[key].append((_sha(marker.encode()), obj["object_id"], page))
    sampled = []
    for key, values in sorted(strata.items()):
        for rank, object_id, page in sorted(values)[:per_stratum]:
            image = Path(page["image"])
            try:
                digest = _sha(image.read_bytes())
            except OSError as error:
                errors.append(
                    {"layer": "sample", "path": str(image), "error": str(error)}
                )
                digest = None
            sampled.append(
                {
                    "stratum": key,
                    "object_id": object_id,
                    "scan": page["scan"],
                    "image": str(image),
                    "sha256": digest,
                    "rank": rank,
                }
            )
    return sampled, {key: len(rows) for key, rows in sorted(strata.items())}


def audit(
    backup: Path,
    results: Path,
    catalogues: Path,
    model: str,
    schema_path: Path | None,
    sample_size: int,
) -> dict:
    inputs: dict[str, str] = {}
    errors: list[dict] = []
    schema = None
    if schema_path is not None:
        schema_data = _read(schema_path, inputs)
        grammar = _xml(schema_data)
        relaxng = "{http://relaxng.org/ns/structure/1.0}"
        if any(
            node.tag in {f"{relaxng}include", f"{relaxng}externalRef"}
            for node in grammar.iter()
        ):
            raise ValueError(
                "Use a self-contained RelaxNG schema so the recorded hash covers its inputs"
            )
        schema = etree.RelaxNG(grammar)
    source_objects, catalogue_without_backup = _inventory(
        backup, catalogues, inputs, errors
    )
    locations = {(obj.collection, obj.object_id) for obj in source_objects}
    unexpected_artifacts = []
    models: dict[tuple[str, str], list[str]] = defaultdict(list)
    for collection, _, _ in SOURCES:
        folder = results / collection
        try:
            children = sorted(folder.iterdir())
        except OSError as error:
            errors.append(
                {"layer": "results", "path": str(folder), "error": str(error)}
            )
            continue
        for path in children:
            match = MODEL_FILE.fullmatch(path.name)
            tei_match = re.fullmatch(
                r"(o_szd\.[0-9]+)(?:\.enriched)?\.tei\.xml", path.name
            )
            if match and match[2] not in {"page", "layout", "consensus"}:
                models[collection, match[1]].append(match[2])
            object_id = match[1] if match else tei_match[1] if tei_match else None
            if object_id and (collection, object_id) not in locations:
                unexpected_artifacts.append(str(path))

    objects = []
    for obj in source_objects:
        try:
            objects.append(
                _audit_object(
                    obj,
                    results,
                    model,
                    schema,
                    inputs,
                    errors,
                    models[obj.collection, obj.object_id],
                )
            )
        except (AttributeError, TypeError, ValueError) as error:
            errors.append(
                {
                    "layer": "object",
                    "object_id": obj.object_id,
                    "collection": obj.collection,
                    "error": str(error),
                }
            )
            objects.append(
                {
                    "object_id": obj.object_id,
                    "collection": obj.collection,
                    "source_basis": "object_audit_failed",
                    "flags": ["object_audit_failed"],
                    "scans": [],
                }
            )
    sample, population = _review_sample(objects, sample_size, errors)
    worklist = [
        {
            "collection": obj["collection"],
            "object_id": obj["object_id"],
            "scan": row["scan"],
            "image_available": row["image"] is not None,
            "flags": row["flags"],
        }
        for obj in objects
        for row in obj["scans"]
        if row["flags"]
    ]
    return {
        "format": "szd-scan-inventory-v1",
        "scope": "configured local collections and catalogue entries with object PIDs",
        "definitions": {
            "physical_denominator": "METS PHYSICAL IMG identifiers. Local-image-only and unknown listed separately.",
            "htr_coverage": "Saved page records, text presence and physical binding. No accuracy inference.",
            "tei_verification": "Strict XML, page and facsimile binding, selected local pointers and optional RelaxNG.",
            "recorded_review": "Existing source field only. The audit makes no editorial status transition.",
            "unflagged_sample": "Deterministic SHA-256 order per collection and model-assigned content class. No HTR or source page flag and stored document needs_review false. Downstream export coverage is separate.",
        },
        "summary": {
            "objects": len(objects),
            "objects_by_collection": dict(
                Counter(row["collection"] for row in objects)
            ),
            "objects_by_source_basis": dict(
                Counter(row["source_basis"] for row in objects)
            ),
            "scans_by_source_basis": dict(
                Counter(
                    row["source_basis"]
                    for obj in objects
                    for row in obj["scans"]
                    if row["expected"]
                )
            ),
            "document_flags": dict(
                Counter(flag for obj in objects for flag in obj["flags"])
            ),
            "scan_flags": dict(
                Counter(
                    flag
                    for obj in objects
                    for row in obj["scans"]
                    for flag in row["flags"]
                )
            ),
            "recorded_editorial_status": dict(
                Counter(
                    obj.get("htr_recorded_review_status") or "no_record"
                    for obj in objects
                )
            ),
        },
        "catalogue_object_ids_without_backup": catalogue_without_backup,
        "unexpected_result_artifacts": unexpected_artifacts,
        "unflagged_eligible_by_stratum": population,
        "unflagged_sample": sample,
        "flagged_worklist": worklist,
        "input_sha256": inputs,
        "errors": errors,
        "objects": objects,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--backup",
        type=Path,
        default=Path(
            os.environ.get(
                "SZD_BACKUP_ROOT", Path.home() / "Documents/PROJECTS/szd-backup/data"
            )
        ),
    )
    parser.add_argument("--results", type=Path, default=PROJECT / "results")
    parser.add_argument("--catalogues", type=Path, default=PROJECT / "data")
    parser.add_argument(
        "--model", default=os.environ.get("HTR_MODEL", "gemini-3.1-flash-lite-preview")
    )
    parser.add_argument("--tei-schema", type=Path)
    parser.add_argument("--sample-per-stratum", type=int, default=2)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.sample_per_stratum < 1:
        parser.error("--sample-per-stratum must be positive")
    if not re.fullmatch(r"[A-Za-z0-9.-]+", args.model):
        parser.error("--model must be a model identifier without path separators")
    output = args.output.resolve()
    inputs = (args.backup.resolve(), args.results.resolve(), args.catalogues.resolve())
    if any(output.is_relative_to(source) for source in inputs) or (
        args.tei_schema is not None and output == args.tei_schema.resolve()
    ):
        parser.error("--output must be outside all input paths")
    if not output.parent.is_dir():
        parser.error("--output parent must exist")
    if any(not source.is_dir() for source in inputs):
        parser.error("Backup, results and catalogue roots must be readable directories")
    try:
        report = audit(*inputs, args.model, args.tei_schema, args.sample_per_stratum)
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=output.parent, delete=False
        ) as file:
            temporary = Path(file.name)
            try:
                json.dump(report, file, ensure_ascii=False, indent=2, sort_keys=True)
                file.write("\n")
                file.close()
                temporary.replace(output)
            finally:
                temporary.unlink(missing_ok=True)
    except (
        OSError,
        ValueError,
        etree.XMLSyntaxError,
        etree.RelaxNGParseError,
    ) as error:
        print(f"FEHLER {error}", file=sys.stderr)
        return 1
    print(f"OK {report['summary']['objects']} objects inventoried. Report {output}")
    if report["errors"]:
        print(
            f"WARNUNG {len(report['errors'])} item errors retained in the report",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
