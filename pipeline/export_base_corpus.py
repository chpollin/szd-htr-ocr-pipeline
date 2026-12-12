"""Build a separate base TEI snapshot from audit_scan_inventory and saved HTR.

Run export_base_corpus.py INVENTORY TEI_ALL_RNG NEW_DIRECTORY. The local
inventory defines physical coverage. Never infer a reading for an absent
scan or inherit a release for a changed text. See transcription-verification.
"""

import argparse
import json
import re
from collections import Counter
from hashlib import sha256
from os.path import relpath
from pathlib import Path

from audit_scan_inventory import NONCONTENT_TYPES, PID, TEI, XML_ID
from config import BACKUP_ROOT, COLLECTIONS, RESULTS_BASE
from export_tei import build_tei
from lxml import etree


def read_result(row: dict, hashes: dict) -> tuple[dict, str | None]:
    collection, oid = row["collection"], row["object_id"]
    model = row["htr_requested_model"]
    if (
        collection not in COLLECTIONS
        or not PID.fullmatch(oid)
        or not re.fullmatch(r"[\w.-]+", model)
    ):
        raise ValueError("Invalid collection, object or model identifier")
    path = RESULTS_BASE / collection / f"{oid}_{model}.json"
    expected = hashes.get(str(path))
    if expected is None and not path.exists():
        return {}, None
    content = path.read_bytes()
    if sha256(content).hexdigest() != expected:
        raise ValueError(f"{oid}: stale inventory")
    data = json.loads(content)
    if (data["object_id"], data["collection"], data["model"]) != (
        oid,
        collection,
        model,
    ):
        raise ValueError(f"{oid}: unexpected HTR identity")
    return data, expected


def project(row: dict, data: dict, folder: Path) -> tuple[dict, dict]:
    """Withhold ambiguous scan assignments and expose them in the manifest."""
    oid = row["object_id"]
    meta = data.get("metadata", {})
    raw_pages = data.get("result", {}).get("pages", [])
    pages = {p["page"]: p for p in raw_pages}
    counts = Counter(p["page"] for p in raw_pages)
    expected = row["expected_scan_sequence"]
    if len(set(expected)) != len(expected) or any(
        type(n) is not int or n < 1 for n in expected
    ):
        raise ValueError(f"{oid}: ambiguous physical sequence")
    scans = {s["scan"]: s for s in row["scans"]}
    source = {
        "id": oid,
        "collection": row["collection"],
        "title": meta.get("title"),
        "shelfmark": meta.get("signature"),
        "images": [],
    }
    pj = {"source": source, "provenance": {"model": data.get("model")}, "pages": []}
    audit = {
        "basis": row["source_basis"],
        "gaps": {},
        "empty": [],
        "outside": sorted(pages.keys() - set(expected)),
        "recorded_review": row["htr_recorded_review_status"],
        "controls": [],
    }
    for n in expected:
        scan = scans[n]
        page = pages.get(n, {})
        flags = set(scan["flags"])
        reason = None
        if not page or "htr_placeholder" in flags:
            reason = "untranscribed"
        elif (
            counts[n] != 1 or "htr_source_image_binding_missing_or_mismatched" in flags
        ):
            reason = "uncertainAlignment"
        elif not (page.get("transcription") or "").strip():
            if page.get("type") in NONCONTENT_TYPES:
                audit["empty"].append(n)
            else:
                reason = "missingText"
        if reason:
            audit["gaps"][n] = reason
        text = "" if reason else page["transcription"]
        text, changes = re.subn(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "\ufffd", text)
        if changes:
            audit["controls"].append([n, changes])
        pj["pages"].append({"page": n, "text": text})
        # A local backup filename does not establish a public image URL.
        image = Path(scan["image"]) if scan["image"] else None
        if image and (not image.is_relative_to(BACKUP_ROOT) or not image.is_file()):
            raise ValueError(f"{oid}: unavailable or unexpected image")
        source["images"].append(
            Path(relpath(image, folder)).as_posix() if image else ""
        )
    return pj, audit


def apply_reading(pj: dict, audit: dict, edit: dict, folder: Path) -> None:
    """Apply a scan-bound machine reading only to its frozen source version."""
    if edit["source_sha256"] != audit["source_sha256"]:
        raise ValueError("Reading refers to another transcription")
    n = edit["scan"]
    page = next(p for p in pj["pages"] if p["page"] == n)
    image = folder / pj["source"]["images"][pj["pages"].index(page)]
    if not edit["before"] or page["text"].count(edit["before"]) != 1:
        raise ValueError("Missing or ambiguous edit anchor")
    if sha256(image.read_bytes()).hexdigest() != edit["image_sha256"]:
        raise ValueError("Image changed since collation")
    page["text"] = page["text"].replace(edit["before"], edit["after"])
    audit.setdefault("agent_readings", []).append(edit)


def render(pj: dict, audit: dict) -> bytes:
    root = etree.fromstring(build_tei(pj).encode())
    pub = root.find(f".//{TEI}publicationStmt/{TEI}p")
    pub.text = "Local working transcription. No editorial release. See manifest.json for source and review scope."
    if audit.get("agent_readings"):
        pub.text += " Includes provisional agent readings documented in the manifest."
    for pb in root.iter(TEI + "pb"):
        n = int(pb.get("n"))
        if n in audit["gaps"]:
            p = etree.Element(TEI + "p")
            etree.SubElement(
                p, TEI + "gap", reason=audit["gaps"][n], unit="page", quantity="1"
            )
            pb.addnext(p)
    if not pj["pages"]:
        div = root.find(f".//{TEI}div")
        etree.SubElement(
            etree.SubElement(div, TEI + "p"), TEI + "gap", reason="unknownExtent"
        )
    ids = {e.get(XML_ID) for e in root.iter() if e.get(XML_ID)}
    if any(
        p.get("facs", "")[1:] not in ids for p in root.iter(TEI + "pb") if p.get("facs")
    ):
        raise ValueError("Unresolved facsimile pointer")
    return etree.tostring(root, encoding="utf-8", xml_declaration=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("schema", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--readings", type=Path)
    args = parser.parse_args()
    readings = json.loads(args.readings.read_bytes()) if args.readings else {}
    inventory = args.inventory.read_bytes()
    report = json.loads(inventory)
    if report["format"] != "szd-scan-inventory-v1":
        parser.error("Expected szd-scan-inventory-v1")
    if any(
        args.output.resolve().is_relative_to(p.resolve())
        for p in (RESULTS_BASE, BACKUP_ROOT)
    ):
        parser.error("Keep the export separate from research inputs")
    schema = etree.RelaxNG(file=str(args.schema))
    args.output.mkdir()
    manifest = {
        "inventory": sha256(inventory).hexdigest(),
        "schema": sha256(args.schema.read_bytes()).hexdigest(),
        "objects": {},
    }
    for row in report["objects"]:
        oid = row["object_id"]
        data, fingerprint = read_result(row, report["input_sha256"])
        folder = args.output.resolve() / row["collection"]
        pj, audit = project(row, data, folder)
        audit["source_sha256"] = fingerprint
        for edit in readings.pop(oid, []):
            apply_reading(pj, audit, edit, folder)
        xml = render(pj, audit)
        schema.assertValid(etree.fromstring(xml))
        folder.mkdir(exist_ok=True)
        with (folder / f"{oid}.tei.xml").open("xb") as file:
            file.write(xml)
        if oid in manifest["objects"]:
            raise ValueError(f"Duplicate object {oid}")
        audit.update(
            collection=row["collection"],
            model=data.get("model"),
            xml_sha256=sha256(xml).hexdigest(),
            pages=len(pj["pages"]),
            text_pages=sum(bool(p["text"].strip()) for p in pj["pages"]),
        )
        manifest["objects"][oid] = audit
    if readings:
        raise ValueError("Readings outside inventory")
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
