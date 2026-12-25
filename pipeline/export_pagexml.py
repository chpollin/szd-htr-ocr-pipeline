"""SZD-HTR PAGE XML Export: transcription and layout regions, one PAGE XML 2019 file per page.

Usage:
    python pipeline/export_pagexml.py o_szd.100 -c lebensdokumente
    python pipeline/export_pagexml.py --all [--dry-run] [--new]

Covers the objects with a layout file. Rewrites exactly the exports whose content
is outdated, see export_metadata.py. File names and matching follow the position
of a page in the result, because a page number can occur twice.
"""

import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from config import results_dir_for
from export_metadata import (
    export_parser,
    load_result_and_layout,
    run_export,
    warn,
    write_export,
    xml_document,
)

PAGE_NS = "http://schema.primaresearch.org/PAGE/gts/pagecontent/2019-07-15"
ET.register_namespace("", PAGE_NS)


DEFAULT_SIZE = (4912, 7360)
# Holds the text of a page for which the layout analysis found no region.
FULL_PAGE = {"id": "r1", "type": "paragraph", "bbox": [0, 0, 100, 100], "reading_order": 1, "lines": 1}


# --- Text Alignment ---

def _split_text_to_regions(transcription: str, regions: list[dict]) -> dict[str, str]:
    """Split OCR transcription text across layout regions by estimated line count.

    Returns dict mapping region id → text.
    """
    if not regions or not transcription:
        return {}

    # Sort by reading order
    sorted_regions = sorted(regions, key=lambda r: r.get("reading_order", 0))

    lines = transcription.split("\n")
    total_estimated = sum(r.get("lines", 1) for r in sorted_regions)
    if total_estimated == 0:
        total_estimated = len(sorted_regions)

    result = {}
    line_idx = 0
    for region in sorted_regions:
        est_lines = region.get("lines", 1)
        # Proportional allocation based on estimated lines
        if total_estimated > 0:
            share = max(1, round(len(lines) * est_lines / total_estimated))
        else:
            share = max(1, len(lines) // len(sorted_regions))

        region_lines = lines[line_idx : line_idx + share]
        result[region["id"]] = "\n".join(region_lines)
        line_idx += share

    # Assign remaining lines to last region
    if line_idx < len(lines) and sorted_regions:
        last_id = sorted_regions[-1]["id"]
        remaining = "\n".join(lines[line_idx:])
        if result.get(last_id):
            result[last_id] += "\n" + remaining
        else:
            result[last_id] = remaining

    return result


# --- Coordinate Conversion ---

def _bbox_to_coords(bbox: list[float], img_w: int, img_h: int) -> str:
    """Convert [x%, y%, w%, h%] to PAGE XML polygon points string."""
    x_pct, y_pct, w_pct, h_pct = bbox
    x1 = round(x_pct / 100 * img_w)
    y1 = round(y_pct / 100 * img_h)
    x2 = round((x_pct + w_pct) / 100 * img_w)
    y2 = round((y_pct + h_pct) / 100 * img_h)
    # Clamp to image bounds
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(img_w, x2), min(img_h, y2)
    return f"{x1},{y1} {x2},{y1} {x2},{y2} {x1},{y2}"


# --- Region Type Mapping ---

REGION_TYPE_MAP = {
    "paragraph": "paragraph",
    "heading": "heading",
    "list": "list-label",
    "table": "other",
    "marginalia": "marginalia",
}


# --- PAGE XML Generation ---

def generate_page_xml(
    image_filename: str,
    img_w: int,
    img_h: int,
    regions: list[dict],
    text_map: dict[str, str],
    created: str,
    last_change: str,
    comment: str = "",
) -> ET.Element:
    """Generate a PAGE XML tree for a single page."""
    pcgts = ET.Element(f"{{{PAGE_NS}}}PcGts")

    # Metadata
    metadata = ET.SubElement(pcgts, f"{{{PAGE_NS}}}Metadata")
    creator = ET.SubElement(metadata, f"{{{PAGE_NS}}}Creator")
    creator.text = "szd-htr-pipeline"
    ET.SubElement(metadata, f"{{{PAGE_NS}}}Created").text = created
    ET.SubElement(metadata, f"{{{PAGE_NS}}}LastChange").text = last_change
    if comment:
        ET.SubElement(metadata, f"{{{PAGE_NS}}}Comments").text = comment

    # Page
    page = ET.SubElement(pcgts, f"{{{PAGE_NS}}}Page")
    page.set("imageFilename", image_filename)
    page.set("imageWidth", str(img_w))
    page.set("imageHeight", str(img_h))

    if not regions:
        return pcgts

    # Reading order
    sorted_regions = sorted(regions, key=lambda r: r.get("reading_order", 0))
    ro = ET.SubElement(page, f"{{{PAGE_NS}}}ReadingOrder")
    og = ET.SubElement(ro, f"{{{PAGE_NS}}}OrderedGroup")
    og.set("id", "ro")
    for i, region in enumerate(sorted_regions):
        ref = ET.SubElement(og, f"{{{PAGE_NS}}}RegionRefIndexed")
        ref.set("regionRef", region["id"])
        ref.set("index", str(i))

    # Text regions
    for region in sorted_regions:
        rid = region["id"]
        rtype = REGION_TYPE_MAP.get(region.get("type", "paragraph"), "paragraph")

        tr = ET.SubElement(page, f"{{{PAGE_NS}}}TextRegion")
        tr.set("id", rid)
        tr.set("type", rtype)
        if region.get("label"):
            tr.set("custom", f'structure {{type:{region["type"]};}} label {{{region["label"]}}};')

        # Coordinates
        coords = ET.SubElement(tr, f"{{{PAGE_NS}}}Coords")
        coords.set("points", _bbox_to_coords(region.get("bbox", [0, 0, 100, 100]), img_w, img_h))

        # Text
        text = text_map.get(rid, "")
        if text:
            te = ET.SubElement(tr, f"{{{PAGE_NS}}}TextEquiv")
            unicode_el = ET.SubElement(te, f"{{{PAGE_NS}}}Unicode")
            unicode_el.text = text

    return pcgts


def _dates(path: Path, page: dict) -> tuple[str, str]:
    """Creation date and date of the last correction of a page.

    The creation date is kept from the existing file, so that a second run writes
    the same bytes.
    """
    created = ET.parse(path).findtext(".//{*}Created") if path.exists() else None
    created = created or datetime.now(timezone.utc).isoformat()
    edits = [entry["edited_at"] for entry in page.get("edit_history") or [] if entry.get("edited_at")]
    return created, max([created, *edits], key=_as_time)


def _as_time(value: str) -> datetime:
    time = datetime.fromisoformat(value.replace("Z", "+00:00"))  # Python 3.10 does not read "Z"
    return time if time.tzinfo else time.replace(tzinfo=timezone.utc)


def export_object_pagexml(object_id: str, collection: str, *, new: bool = False, dry_run: bool = False) -> str:
    """Bring the PAGE XML files of an object up to date and delete those of vanished pages.

    Returns the outcome for the object as a whole, see write_export().
    """
    result, layout = load_result_and_layout(object_id, collection)
    if not layout:
        raise FileNotFoundError("keine Layout-Daten, zuerst pipeline/layout_analysis.py ausführen")
    out_dir = results_dir_for(collection) / f"{object_id}_page"
    present = {p for p in out_dir.glob("page_*.xml") if re.fullmatch(r"page_\d{3,}\.xml", p.name)}
    if not present and not new:
        return "missing"

    pages = result.get("result", {}).get("pages", [])
    images = result.get("metadata", {}).get("images", [])
    layout_pages = {lp["page"]: lp for lp in layout.get("pages", [])}
    sizes = Counter(
        (lp["image_width_px"], lp["image_height_px"])
        for lp in layout_pages.values() if lp.get("image_width_px") and lp.get("image_height_px")
    )

    outcomes = set()
    written = set()
    unmeasured = 0
    for position in range(1, max([len(pages), *layout_pages]) + 1):
        page = pages[position - 1] if position <= len(pages) else {}
        text = page.get("transcription") or ""
        lp = layout_pages.get(position, {})
        if not lp and not text.strip():
            continue
        regions = lp.get("regions") or ([FULL_PAGE] if text.strip() else [])
        width, height = lp.get("image_width_px"), lp.get("image_height_px")
        comment = ""
        if not (width and height):
            # PAGE requires a size; the full-page region is right for any.
            width, height = sizes.most_common(1)[0][0] if sizes else DEFAULT_SIZE
            comment = "Image size not measured, taken from other pages or a default."
            unmeasured += 1
        image = lp.get("image_filename") or (images[position - 1] if position <= len(images) else f"IMG_{position}.jpg")
        path = out_dir / f"page_{position:03d}.xml"
        root = generate_page_xml(
            image, width, height, regions, _split_text_to_regions(text, regions), *_dates(path, page), comment,
        )
        outcomes.add(write_export(path, xml_document(root, object_id), new=True, dry_run=dry_run))
        written.add(path)

    for path in present - written:
        outcomes.add("exported")
        if not dry_run:
            path.unlink()
    if "exported" not in outcomes:
        return "unchanged"
    if unmeasured:
        warn(object_id, f"{unmeasured} Seiten ohne gemessene Bildgröße")
    return "exported"


def _has_layout(object_id: str, collection: str) -> bool:
    return (results_dir_for(collection) / f"{object_id}_layout.json").exists()


if __name__ == "__main__":
    sys.exit(run_export(export_parser("PAGE XML 2019 je Seite."), export_object_pagexml, applies=_has_layout))
