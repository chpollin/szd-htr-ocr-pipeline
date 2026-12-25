"""SZD-HTR Page-JSON Export: Pipeline-JSON + Layout-JSON + TEI → Page-JSON v0.2.

Merges pipeline outputs (transcription + optional layout + descriptive metadata)
into a single Page-JSON file per object, conforming to schemas/page-json-v0.2.json.

Specification: knowledge/page-json-architecture.md
Schema:        schemas/page-json-v0.2.json

Usage:
    python pipeline/export_page_json.py o_szd.100 -c lebensdokumente
    python pipeline/export_page_json.py -c werke
    python pipeline/export_page_json.py --all [--dry-run] [--new]

Rewrites exactly the exports whose content is outdated, see export_metadata.py.
"""

import json
import sys

from config import results_dir_for
from export_metadata import (
    PUBLIC_PAGE_NOTES,
    descriptive_metadata,
    export_parser,
    language_code,
    load_result_and_layout,
    run_export,
    warn,
    warn_missing_fields,
    write_export,
)
from result_files import read_json

# --- Document type mapping ---

OBJECTTYP_MAP = {
    "manuskript": "manuscript", "notizbuch": "notebook", "tagebuch": "diary",
    "typoskript": "typescript", "typoskriptdurchschlag": "typescript",
    "karte": "postcard", "postkarte": "postcard",
    "kalender": "calendar", "register": "register", "kontorbuch": "ledger",
    "korrekturfahne": "proof_sheet", "druckfahne": "proof_sheet",
    "zeitungsausschnitt": "newspaper_clipping",
    "konvolut": "mixed_materials", "briefumschlag": "letter",
}


def _map_document_type(objecttyp: str, classification: str, collection: str) -> str:
    """Map TEI objecttyp to Page-JSON document_type enum."""
    if collection == "korrespondenzen":
        return "letter"
    otyp = (objecttyp or "").lower()
    for key, val in OBJECTTYP_MAP.items():
        if key in otyp:
            return val
    classif = (classification or "").lower()
    if "rechtsdokumente" in classif or "finanzen" in classif:
        return "form"
    if "verlagsvertr" in classif:
        return "certificate"
    return "manuscript"


def _build_descriptive_metadata(full_meta: dict) -> dict:
    """Build the descriptive_metadata block."""
    dm = {}

    if full_meta.get("creators"):
        dm["creator"] = full_meta["creators"]

    if full_meta.get("subject"):
        dm["subject"] = full_meta["subject"]

    if full_meta.get("origin_place"):
        dm["origin_place"] = full_meta["origin_place"]

    if full_meta.get("extent"):
        dm["extent"] = full_meta["extent"]

    if full_meta.get("rights"):
        dm["rights"] = full_meta["rights"]

    if full_meta.get("holding"):
        dm["holding"] = full_meta["holding"]

    if full_meta.get("provenance"):
        dm["provenance"] = full_meta["provenance"]

    # Physical description
    phys = {}
    if full_meta.get("writing_instrument"):
        phys["writing_instrument"] = full_meta["writing_instrument"]
    if full_meta.get("writing_material"):
        phys["writing_material"] = full_meta["writing_material"]
    if full_meta.get("hands"):
        phys["hands"] = full_meta["hands"]
    if full_meta.get("dimensions"):
        phys["dimensions"] = full_meta["dimensions"]
    if full_meta.get("binding"):
        phys["binding"] = full_meta["binding"]
    if full_meta.get("inscriptions"):
        phys["inscriptions"] = full_meta["inscriptions"]
    if phys:
        dm["physical_description"] = phys

    if full_meta.get("notes"):
        dm["notes"] = full_meta["notes"]

    return dm


LETTER_COLLECTIONS = ("korrespondenzen", "autographen")


def build_page_json(object_id: str, collection: str) -> tuple[dict, dict]:
    """Page-JSON of an object from its current sources, and the metadata used for it."""
    ocr_data, layout_data = load_result_and_layout(object_id, collection)
    meta = ocr_data.get("metadata", {})
    result = ocr_data.get("result", {})
    qs = ocr_data.get("quality_signals", {})
    full_meta = descriptive_metadata(object_id, collection, ocr_data)
    if collection not in LETTER_COLLECTIONS:
        # Outside the letters the other sources only have placeholders where the
        # catalogue leaves these open: "Zweig, Stefan" also for articles by others,
        # shelf marks cut off at the folder.
        for key in ("signature", "creators"):
            full_meta[key] = full_meta["catalogue"].get(key)

    # --- Build source ---
    source = {
        "id": object_id,
        "title": full_meta["title"],
        "language": language_code(full_meta.get("language")),
        "collection": collection,
        "shelfmark": full_meta.get("signature") or "",
        "images": meta.get("images", []),
    }
    if full_meta.get("date"):
        source["date"] = full_meta["date"]

    doc_type = _map_document_type(
        full_meta.get("objecttyp", ""),
        full_meta.get("classification", ""),
        collection,
    )
    source["document_type"] = doc_type

    if full_meta.get("holding", {}).get("repository"):
        source["repository"] = full_meta["holding"]["repository"]

    # Descriptive metadata (v0.2)
    dm = _build_descriptive_metadata(full_meta)
    if dm:
        source["descriptive_metadata"] = dm

    # Project-specific
    source["additional"] = {"group": ocr_data.get("group", "")}
    ctx = ocr_data.get("context", "")
    if ctx:
        source["additional"]["context"] = ctx

    # --- Build provenance ---
    # The result files record no time of the transcription. Older exports hold the
    # time of their first export; it is kept and never replaced by the current time.
    published = results_dir_for(collection) / f"{object_id}_page.json"
    created_at = read_json(published)["provenance"].get("created_at") if published.exists() else None
    provenance = {
        "model": ocr_data["model"],
        **({"created_at": created_at} if created_at else {}),
        "provider": "google",
        "pipeline": "szd-htr",
        "prompt_layers": ["system", f"group_{ocr_data.get('group', 'handschrift')}",
                          "object_context"],
        "parameters": {"temperature": 0.1},
    }

    # --- Build pages ---
    pages = []
    ocr_pages = result.get("pages", [])
    public_notes = PUBLIC_PAGE_NOTES.get((collection, object_id))
    # The layout analysis counts scans, so it is matched by position. A page
    # number can occur twice in a result.
    layout_pages = {lp["page"]: lp for lp in (layout_data or {}).get("pages", [])}

    for position, p in enumerate(ocr_pages, 1):
        page_num = p.get("page", 1)
        page_obj = {
            "page": page_num,
            "type": p.get("type", "content"),
            "text": p.get("transcription", ""),
        }
        note = p.get("notes") if public_notes is None else public_notes.get(page_num)
        if note:
            page_obj["notes"] = note

        # Merge layout
        lp = layout_pages.get(position)
        if lp:
            if lp.get("image_filename"):
                page_obj["image"] = lp["image_filename"]
            if lp.get("image_width_px"):
                page_obj["image_width"] = lp["image_width_px"]
            if lp.get("image_height_px"):
                page_obj["image_height"] = lp["image_height_px"]
            if lp.get("regions"):
                page_obj["regions"] = lp["regions"]

        pages.append(page_obj)

    # --- Assemble Page-JSON ---
    page_json = {
        "page_json": "0.2",
        "source": source,
        "provenance": provenance,
        "pages": pages,
    }

    if result.get("confidence"):
        page_json["confidence"] = result["confidence"]
    if result.get("confidence_notes"):
        page_json["confidence_notes"] = result["confidence_notes"]

    # Quality signals
    if qs:
        page_json["quality"] = {
            "needs_review": qs.get("needs_review", False),
            "needs_review_reasons": qs.get("needs_review_reasons", []),
            "total_chars": qs.get("total_chars", 0),
            "total_words": qs.get("total_words", 0),
            "language_detected": qs.get("language_detected", ""),
            "language_match": qs.get("language_match", True),
        }

    for block in ("review", "consult"):
        if ocr_data.get(block):
            page_json[block] = ocr_data[block]

    return page_json, full_meta


def export_object(object_id: str, collection: str, *, new: bool = False, dry_run: bool = False) -> str:
    """Bring the Page-JSON of an object up to date. Returns the outcome of write_export()."""
    page_json, full_meta = build_page_json(object_id, collection)
    path = results_dir_for(collection) / f"{object_id}_page.json"
    if new and not path.exists():
        warn_missing_fields(object_id, full_meta)
    content = json.dumps(page_json, indent=2, ensure_ascii=False, allow_nan=False)
    outcome = write_export(path, content, new=new, dry_run=dry_run)
    local = [url for url in page_json["source"]["images"] if "://" not in url]
    if local and outcome == "exported":
        # They stay in the list, because the page order depends on it.
        warn(object_id, f"{len(local)} Scans nur als Dateiname ohne öffentliche Adresse, z.B. {local[0]}")
    return outcome


if __name__ == "__main__":
    sys.exit(run_export(export_parser("Page-JSON v0.2 je Objekt."), export_object))
