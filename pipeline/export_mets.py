"""SZD-HTR METS/MODS Export: OCR + Layout + TEI-Metadaten → METS-Container.

Generates METS XML containers with embedded MODS descriptive metadata,
fileSec (image + optional PAGE XML references), and physical structMap.
Follows the GAMS METS structure used at University of Graz.

Specification: knowledge/architecture.md (section Archivformat)
GAMS template:  {backup}/o_szd.*/mets.xml

Usage:
    python pipeline/export_mets.py o_szd.100 -c lebensdokumente
    python pipeline/export_mets.py -c werke
    python pipeline/export_mets.py --all [--dry-run] [--new]

Rewrites exactly the exports whose content is outdated, see export_metadata.py.
Links the PAGE XML files present beside the result, so run export_pagexml.py first.
"""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from config import results_dir_for
from export_metadata import (
    descriptive_metadata,
    export_parser,
    language_code,
    load_result_and_layout,
    run_export,
    warn,
    warn_missing_fields,
    write_export,
    xml_document,
)

# --- Namespaces ---

METS_NS = "http://www.loc.gov/METS/"
MODS_NS = "http://www.loc.gov/mods/v3"
XLINK_NS = "http://www.w3.org/1999/xlink"
DV_NS = "http://dfg-viewer.de/"
EXIF_NS = "http://ns.adobe.com/exif/1.0/"
XMPMETA_NS = "adobe:ns:meta/"

ET.register_namespace("mets", METS_NS)
ET.register_namespace("mods", MODS_NS)
ET.register_namespace("xlink", XLINK_NS)
ET.register_namespace("dv", DV_NS)
ET.register_namespace("exif", EXIF_NS)
ET.register_namespace("x", XMPMETA_NS)


# --- MODS Builder ---

def _build_mods(full_meta: dict, pid: str) -> ET.Element:
    """Build a MODS element from the descriptive metadata of an object."""
    mods = ET.Element(f"{{{MODS_NS}}}mods")

    # titleInfo
    title_info = ET.SubElement(mods, f"{{{MODS_NS}}}titleInfo")
    title_el = ET.SubElement(title_info, f"{{{MODS_NS}}}title")
    title_el.text = full_meta["title"]
    sig = full_meta.get("signature", "")

    # name (creators with roles and GND)
    creators = full_meta.get("creators", [])
    for creator in creators:
        name_el = ET.SubElement(mods, f"{{{MODS_NS}}}name", type="personal")
        display = ET.SubElement(name_el, f"{{{MODS_NS}}}displayForm")
        display.text = creator.get("name", "")
        if creator.get("role"):
            role_el = ET.SubElement(name_el, f"{{{MODS_NS}}}role")
            role_term = ET.SubElement(role_el, f"{{{MODS_NS}}}roleTerm", type="text")
            role_term.text = creator["role"]
        if creator.get("gnd"):
            name_id = ET.SubElement(name_el, f"{{{MODS_NS}}}nameIdentifier", type="gnd")
            name_id.text = creator["gnd"]

    # language
    lang_text = full_meta.get("language", "").strip()
    if lang_text:
        lang_code = language_code(lang_text)
        lang_el = ET.SubElement(mods, f"{{{MODS_NS}}}language")
        if lang_text != lang_code:
            lt = ET.SubElement(lang_el, f"{{{MODS_NS}}}languageTerm", type="text")
            lt.text = lang_text
        lt_code = ET.SubElement(lang_el, f"{{{MODS_NS}}}languageTerm",
                                authority="rfc5646", type="code")
        lt_code.text = lang_code

    # originInfo
    date_str = full_meta.get("date", "")
    origin_place = full_meta.get("origin_place", "")
    if date_str or origin_place:
        origin = ET.SubElement(mods, f"{{{MODS_NS}}}originInfo")
        if date_str:
            date_el = ET.SubElement(origin, f"{{{MODS_NS}}}dateCreated")
            date_el.text = date_str
        if origin_place:
            place_el = ET.SubElement(origin, f"{{{MODS_NS}}}place")
            place_term = ET.SubElement(place_el, f"{{{MODS_NS}}}placeTerm", type="text")
            place_term.text = origin_place

    # genre / subject
    objecttyp = full_meta.get("objecttyp", "")
    subjects = full_meta.get("subject", [])
    if objecttyp:
        genre_el = ET.SubElement(mods, f"{{{MODS_NS}}}genre")
        genre_el.text = objecttyp
    if subjects:
        subj_el = ET.SubElement(mods, f"{{{MODS_NS}}}subject")
        for s in subjects:
            topic = ET.SubElement(subj_el, f"{{{MODS_NS}}}topic")
            topic.text = s

    # physicalDescription
    extent = full_meta.get("extent", "")
    dimensions = full_meta.get("dimensions", "")
    writing_instrument = full_meta.get("writing_instrument", "")
    writing_material = full_meta.get("writing_material", "")
    hands = full_meta.get("hands", [])

    if extent or dimensions or writing_instrument or writing_material or hands:
        phys = ET.SubElement(mods, f"{{{MODS_NS}}}physicalDescription")
        if extent:
            ext_el = ET.SubElement(phys, f"{{{MODS_NS}}}extent")
            ext_el.text = extent
        if dimensions:
            dim_el = ET.SubElement(phys, f"{{{MODS_NS}}}extent")
            dim_el.text = dimensions
        if writing_instrument:
            note_el = ET.SubElement(phys, f"{{{MODS_NS}}}note", type="writing_instrument")
            note_el.text = writing_instrument
        if writing_material:
            note_el = ET.SubElement(phys, f"{{{MODS_NS}}}note", type="writing_material")
            note_el.text = writing_material
        for hand in hands:
            note_el = ET.SubElement(phys, f"{{{MODS_NS}}}note", type="script")
            note_el.text = hand

    # location (holding + signature)
    holding = full_meta.get("holding", {})
    if holding.get("repository") or sig:
        loc = ET.SubElement(mods, f"{{{MODS_NS}}}location")
        if holding.get("repository"):
            phys_loc = ET.SubElement(loc, f"{{{MODS_NS}}}physicalLocation")
            phys_loc.text = holding["repository"]
            if holding.get("repository_gnd"):
                phys_loc.set("authority", "gnd")
                phys_loc.set("valueURI", holding["repository_gnd"])
        if sig:
            shelf = ET.SubElement(loc, f"{{{MODS_NS}}}shelfLocator")
            shelf.text = sig

    # identifier
    if pid:
        ident = ET.SubElement(mods, f"{{{MODS_NS}}}identifier", type="urn")
        ident.text = f"info:fedora/{pid}"

    # provenance
    for prov in full_meta.get("provenance", []):
        if prov:
            note_el = ET.SubElement(mods, f"{{{MODS_NS}}}note", type="provenance")
            note_el.text = prov

    # accessCondition (rights)
    rights = full_meta.get("rights", "")
    if rights:
        ac = ET.SubElement(mods, f"{{{MODS_NS}}}accessCondition")
        ac.text = rights

    # notes (from TEI)
    notes = full_meta.get("notes", "")
    if notes:
        note_el = ET.SubElement(mods, f"{{{MODS_NS}}}note")
        note_el.text = notes

    return mods


# --- METS Structure ---

def _build_mets(
    object_id: str,
    mods_el: ET.Element,
    image_urls: list[str],
    pages: list[dict],
    pagexml_dir: Path,
    rights_owner: str,
) -> ET.Element:
    """Build a complete METS document."""
    mets = ET.Element(f"{{{METS_NS}}}mets")

    # --- dmdSec ---
    dmd = ET.SubElement(mets, f"{{{METS_NS}}}dmdSec", ID="DMD.1")
    md_wrap = ET.SubElement(dmd, f"{{{METS_NS}}}mdWrap", MDTYPE="MODS", MIMETYPE="text/xml")
    xml_data = ET.SubElement(md_wrap, f"{{{METS_NS}}}xmlData")
    xml_data.append(mods_el)

    # --- amdSec (rights + provenance) ---
    amd = ET.SubElement(mets, f"{{{METS_NS}}}amdSec", ID="AMD.1")

    # Without a known owner the section is left out; a default would claim a licence.
    if rights_owner:
        rights_md = ET.SubElement(amd, f"{{{METS_NS}}}rightsMD", ID="RMD.1")
        rmd_wrap = ET.SubElement(rights_md, f"{{{METS_NS}}}mdWrap",
                                  MDTYPE="OTHER", MIMETYPE="text/xml", OTHERMDTYPE="DVRIGHTS")
        rmd_data = ET.SubElement(rmd_wrap, f"{{{METS_NS}}}xmlData")
        dv_rights = ET.SubElement(rmd_data, f"{{{DV_NS}}}rights")
        owner_el = ET.SubElement(dv_rights, f"{{{DV_NS}}}owner")
        owner_el.text = rights_owner

    digiprov = ET.SubElement(amd, f"{{{METS_NS}}}digiprovMD", ID="PMD.1")
    dp_wrap = ET.SubElement(digiprov, f"{{{METS_NS}}}mdWrap",
                             MDTYPE="OTHER", MIMETYPE="text/xml", OTHERMDTYPE="DVLINKS")
    dp_data = ET.SubElement(dp_wrap, f"{{{METS_NS}}}xmlData")
    dv_links = ET.SubElement(dp_data, f"{{{DV_NS}}}links")
    ET.SubElement(dv_links, f"{{{DV_NS}}}reference")
    ET.SubElement(dv_links, f"{{{DV_NS}}}presentation")

    # --- fileSec ---
    file_sec = ET.SubElement(mets, f"{{{METS_NS}}}fileSec")

    # Image fileGrp
    img_grp = ET.SubElement(file_sec, f"{{{METS_NS}}}fileGrp", USE="DEFAULT")
    for i, url in enumerate(image_urls, 1):
        file_el = ET.SubElement(img_grp, f"{{{METS_NS}}}file",
                                 ID=f"IMG.{i}", MIMETYPE="image/jpeg")
        flocat = ET.SubElement(file_el, f"{{{METS_NS}}}FLocat", LOCTYPE="URL")
        flocat.set(f"{{{XLINK_NS}}}href", url)

    # PAGE XML fileGrp (if layout data exists)
    page_files = {int(pf.stem[5:]): pf for pf in pagexml_dir.glob("page_*.xml") if pf.stem[5:].isdigit()}
    if page_files:
        page_grp = ET.SubElement(file_sec, f"{{{METS_NS}}}fileGrp", USE="PAGE")
        for position, pf in sorted(page_files.items()):
            file_el = ET.SubElement(page_grp, f"{{{METS_NS}}}file",
                                     ID=f"PAGE.{position}", MIMETYPE="application/xml")
            flocat = ET.SubElement(file_el, f"{{{METS_NS}}}FLocat", LOCTYPE="URL")
            flocat.set(f"{{{XLINK_NS}}}href", f"{object_id}_page/{pf.name}")

    # --- structMap PHYSICAL ---
    struct_phys = ET.SubElement(mets, f"{{{METS_NS}}}structMap", TYPE="PHYSICAL")
    phys_seq = ET.SubElement(struct_phys, f"{{{METS_NS}}}div",
                              ID="PHY.1", TYPE="physSequence")

    pid = object_id.replace("o_szd.", "o:szd.")
    for i, url in enumerate(image_urls, 1):
        page_div = ET.SubElement(phys_seq, f"{{{METS_NS}}}div",
                                  ID=f"DIV.{i}", ORDER=str(i), TYPE="page")
        # A scan known only by its file name has no address in GAMS.
        if "://" in url:
            page_div.set("CONTENTIDS", f"http://gams.uni-graz.at/{pid}/IMG.{i}")
        ET.SubElement(page_div, f"{{{METS_NS}}}fptr", FILEID=f"IMG.{i}")

        # Link PAGE XML if available
        if i in page_files:
            ET.SubElement(page_div, f"{{{METS_NS}}}fptr", FILEID=f"PAGE.{i}")

    # --- structMap LOGICAL ---
    struct_log = ET.SubElement(mets, f"{{{METS_NS}}}structMap", TYPE="LOGICAL")
    log_div = ET.SubElement(struct_log, f"{{{METS_NS}}}div",
                             ADMID="AMD.1", DMDID="DMD.1", ID="LOG.1", TYPE="monograph")
    ET.SubElement(log_div, f"{{{METS_NS}}}div", ID="U.1", TYPE="Textseiten")
    ET.SubElement(log_div, f"{{{METS_NS}}}div", ID="U.2", TYPE="Farbreferenz/Schluss")

    # --- structLink ---
    struct_link = ET.SubElement(mets, f"{{{METS_NS}}}structLink")

    for i in range(1, len(image_urls) + 1):
        ptype = pages[i - 1].get("type", "content") if i <= len(pages) else "content"
        target = "U.1" if ptype == "content" else "U.2"
        sm_link = ET.SubElement(struct_link, f"{{{METS_NS}}}smLink")
        sm_link.set(f"{{{XLINK_NS}}}from", target)
        sm_link.set(f"{{{XLINK_NS}}}to", f"DIV.{i}")

    return mets


# --- Object Export ---

def export_object_mets(object_id: str, collection: str, *, new: bool = False, dry_run: bool = False) -> str:
    """Bring the METS of an object up to date. Returns the outcome of write_export()."""
    ocr_data, _ = load_result_and_layout(object_id, collection)
    image_urls = ocr_data.get("metadata", {}).get("images", [])
    if not image_urls:
        raise ValueError("das Ergebnis nennt keine Scans")

    folder = results_dir_for(collection)
    path = folder / f"{object_id}_mets.xml"
    full_meta = descriptive_metadata(object_id, collection, ocr_data)
    if new and not path.exists():
        warn_missing_fields(object_id, full_meta)
    mets = _build_mets(
        object_id,
        _build_mods(full_meta, object_id.replace("o_szd.", "o:szd.")),
        image_urls,
        ocr_data.get("result", {}).get("pages", []),
        folder / f"{object_id}_page",
        full_meta.get("owner") or full_meta.get("rights", ""),
    )
    outcome = write_export(path, xml_document(mets, object_id), new=new, dry_run=dry_run)
    local = [url for url in image_urls if "://" not in url]
    if local and outcome == "exported":
        warn(object_id, f"{len(local)} Scans nur als Dateiname ohne öffentliche Adresse, z.B. {local[0]}")
    return outcome


if __name__ == "__main__":
    sys.exit(run_export(export_parser("METS/MODS je Objekt."), export_object_mets))
