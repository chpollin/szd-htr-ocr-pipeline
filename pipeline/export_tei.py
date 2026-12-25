"""SZD-HTR TEI Export: Page-JSON v0.2 -> teiCrafter-target TEI (deterministisch).

Faithful Python-Port des Referenz-Prototyps
  teiCrafter/test/tools/szd-pagejson-to-tei.mjs
Erzeugt dieselbe Ausgabe wie der Prototyp; dokumentierte Pruefbereiche
koennen objektbezogen ergaenzt werden. Kein LLM, kein API-Call.

Kontrakt (Quelle der Wahrheit):
  knowledge/converter-reference.md
Abnahme je Datei (gegen die echte teiCrafter-Engine, nicht per Behauptung):
  1. Byte-identischer Round-Trip: serialize(parseEdition(tei)) === tei
  2. Laedt line-level: profile == "line", folios == pages, cells > 0

Drei Byte-Identitaets-Fallen, die hier bewusst behandelt sind:
  * JS Math.round() rundet .5 immer auf (round-half-up) -> jsround(), nicht round().
  * Windows uebersetzt '\\n' -> '\\r\\n' beim Schreiben -> write_export() verhindert das.
  * Template-Whitespace (2-/6-/8-Space-Einrueckung, '\\n        '-Joins) exakt wie im Prototyp.

Usage:
    python pipeline/export_tei.py o_szd.1079 -c korrespondenzen
    python pipeline/export_tei.py -c korrespondenzen
    python pipeline/export_tei.py --all [--dry-run] [--new]

Liest das Page-JSON, daher zuerst export_page_json.py ausfuehren. Erneuert genau
die veralteten Exporte, siehe export_metadata.py.
"""

import functools
import math
import re
import sys
import unicodedata

import export_page_json
from config import results_dir_for
from export_metadata import (
    REVIEW_SCOPES,
    export_parser,
    page_text_sha256,
    run_export,
    write_export,
    xml_safe,
)
from marker_enrich import enrich_line, moved_passages
from result_files import read_json
from reviewer import reviewer_recorded


# --- Escaping (Prototyp: escText / escAttr) ---------------------------------

def esc_text(s) -> str:
    s = "" if s is None else str(s)
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def esc_attr(s) -> str:
    return esc_text(s).replace('"', "&quot;")


# --- slug() (Prototyp: NFKD, Combining-Marks weg, lower, [^a-z0-9]+ -> _) ----

_COMBINING = re.compile(r"[̀-ͯ]")
_NONWORD = re.compile(r"[^a-z0-9]+")
_TRIM = re.compile(r"^_+|_+$")


def slug(s) -> str:
    s = "" if s is None else str(s)
    s = unicodedata.normalize("NFKD", s)
    s = _COMBINING.sub("", s)
    s = s.lower()
    s = _NONWORD.sub("_", s)
    s = _TRIM.sub("", s)
    return s or "x"


def jsround(v: float) -> int:
    """JS Math.round(): rundet .5 immer auf (Richtung +inf).

    Pixelkoordinaten sind nicht-negativ, daher ist floor(v + 0.5) exakt
    Math.round() -- im Gegensatz zu Pythons round() (banker's rounding).
    """
    return math.floor(v + 0.5)


# --- Konverter: Page-JSON -> TEI-String (Port von szd-pagejson-to-tei.mjs) ---

def build_tei(pj: dict, enrich: bool = False, carry_notes: bool = False) -> str:
    src = pj.get("source") or {}
    dm = src.get("descriptive_metadata") or {}
    prov = pj.get("provenance") or {}
    pages = pj.get("pages") or []

    # --- persons (standOff) aus descriptive_metadata.creator ---
    # Eine Person mit zwei Rollen steht dort zweimal, hier einmal.
    persons = []
    for name, gnd in dict.fromkeys((c.get("name"), c.get("gnd") or None) for c in dm.get("creator") or []):
        base = person_id = "pers_" + slug(name)
        number = 2
        while any(p["id"] == person_id for p in persons):
            person_id = f"{base}_{number}"
            number += 1
        persons.append({"id": person_id, "name": name, "gnd": gnd})

    person_xml = "\n".join(
        f'      <person xml:id="{esc_attr(p["id"])}">\n'
        f'        <persName>{esc_text(p["name"])}</persName>\n'
        + (f'        <idno type="GND">{esc_text(p["gnd"])}</idno>\n' if p["gnd"] else "")
        + "      </person>"
        for p in persons
    )

    # --- facsimile: ein surface pro Seite (graphic + zones aus region-bboxes) ---
    # Kommt eine Seitenzahl doppelt vor, zaehlt fuer die IDs die Position der Seite.
    numbers = [page["page"] for page in pages]
    if len(set(numbers)) < len(numbers):
        numbers = list(range(1, len(pages) + 1))

    def zones_for(page: dict, number: int):
        w = page.get("image_width")
        h = page.get("image_height")
        regions = page.get("regions")
        if not w or not h or not isinstance(regions, list):
            return []
        out = []
        for r in regions:
            bb = r.get("bbox") or []
            x, y, bw, bh = bb[0], bb[1], bb[2], bb[3]
            ulx = jsround((x / 100) * w)
            uly = jsround((y / 100) * h)
            lrx = jsround(((x + bw) / 100) * w)
            lry = jsround(((y + bh) / 100) * h)
            typ = f' type="{esc_attr(r.get("type"))}"' if r.get("type") else ""
            out.append(
                f'      <zone xml:id="z_{number}_{esc_attr(r.get("id"))}" '
                f'ulx="{ulx}" uly="{uly}" lrx="{lrx}" lry="{lry}"{typ}/>'
            )
        return out

    images = src.get("images") or []
    surfaces = []
    surface_pages = set()
    for i, (page, number) in enumerate(zip(pages, numbers, strict=True)):
        sid = f"surf_{number}"
        img = (images[i] if i < len(images) else "") or page.get("image") or ""
        zs = zones_for(page, number)
        if not zs and not img:
            continue
        w = page.get("image_width")
        h = page.get("image_height")
        dims = f' ulx="0" uly="0" lrx="{w}" lry="{h}"' if (w and h) else ""
        surfaces.append(
            f'    <surface xml:id="{sid}"{dims}>\n'
            + (f'      <graphic url="{esc_attr(img)}"/>\n' if img else "")
            + (("\n".join(zs) + "\n") if zs else "")
            + "    </surface>"
        )
        surface_pages.add(number)

    # --- body: pb pro Seite; Seitentext -> <p> an Leerzeile, <lb/> pro Zeile ---
    def body_for_page(page: dict, number: int) -> str:
        facs = f' facs="#surf_{number}"' if number in surface_pages else ""
        head = f'      <pb n="{esc_attr(page["page"])}"{facs}/>'
        if carry_notes:  # opt-in: KI-Seitennotiz, attributiert als maschinell/ungeprueft
            note = (page.get("notes") or "").strip()
            if note:
                head += (f'\n      <note resp="#szd-htr-ai" type="page">'
                         f'{esc_text(note)}</note>')
        text = (page.get("text") or "").replace("\r\n", "\n")
        if not text.strip():
            return head  # blank / color_chart: Folio ohne Text (ggf. + Notiz)
        moved = moved_passages(esc_text(text))
        def cell(ln: str) -> str:
            c = esc_text(ln)
            return enrich_line(c, moved) if enrich else c  # enrich nur im opt-in Pfad
        paras = []
        for para in re.split(r"\n{2,}", text):
            inner = "\n        ".join(f"<lb/>{cell(ln)}" for ln in para.split("\n"))
            paras.append(f"      <p>\n        {inner}\n      </p>")
        return head + "\n" + "\n".join(paras)

    body = "\n".join(body_for_page(p, n) for p, n in zip(pages, numbers, strict=True))

    # --- header aus descriptive metadata ---
    title = src.get("title") or src.get("id") or "Untitled"
    resp_list = "\n".join(
        f"        <respStmt><resp>contributor</resp>"
        f'<persName>{esc_text(p["name"])}</persName></respStmt>'
        for p in persons
    )
    resp_block = (resp_list + "\n") if resp_list else ""

    rights = dm.get("rights") or ""
    repo = ""
    holding = dm.get("holding")
    if isinstance(holding, dict):
        repo = holding.get("repository") or ""
    repo = repo or src.get("repository") or ""
    shelf = src.get("shelfmark") or ""
    lang = src.get("language") or "und"
    rv = pj.get("review")
    review_status = rv.get("status") if (isinstance(rv, dict) and rv.get("status")) else "unreviewed"
    model = prov.get("model") or "unknown model"

    historical_review = REVIEW_SCOPES.get((src.get("collection"), src.get("id"), review_status))
    review_scope = ""
    transcription_status = f"transcription {esc_text(review_status)}"
    if not reviewer_recorded(rv if isinstance(rv, dict) else None):
        transcription_status += ", reviewer not recorded"
    if historical_review:
        expected_fingerprint, documented_scope = historical_review
        transcription_status = f"recorded transcription status: {esc_text(review_status)}"
        if page_text_sha256(pages) == expected_fingerprint:
            review_scope = documented_scope
        else:
            transcription_status += " (scope not established for this transcription)"
    notes_stmt = (
        "      <notesStmt>\n"
        f'        <note type="review-scope">{esc_text(review_scope)}</note>\n'
        "      </notesStmt>\n"
        if review_scope else ""
    )
    pub_rights = f" Rights: {esc_text(rights)}." if rights else ""
    pub_p = (
        f"Machine-generated TEI from szd-htr Page-JSON ({esc_text(model)}). "
        f"Structure unreviewed; {transcription_status}.{pub_rights}"
    )
    repo_part = f"\n            <repository>{esc_text(repo)}</repository>" if repo else ""
    shelf_part = (f'\n            <idno type="shelfmark">{esc_text(shelf)}</idno>'
                  if shelf else "")
    obj_id = esc_text(src.get("id") or "")

    header = (
        "  <teiHeader>\n"
        "    <fileDesc>\n"
        "      <titleStmt>\n"
        f"        <title>{esc_text(title)}</title>\n"
        f"{resp_block}      </titleStmt>\n"
        "      <publicationStmt>\n"
        f"        <p>{pub_p}</p>\n"
        "      </publicationStmt>\n"
        f"{notes_stmt}"
        "      <sourceDesc>\n"
        "        <msDesc>\n"
        f"          <msIdentifier>{repo_part}{shelf_part}\n"
        f'            <idno type="objectId">{obj_id}</idno>\n'
        "          </msIdentifier>\n"
        "        </msDesc>\n"
        "      </sourceDesc>\n"
        "    </fileDesc>\n"
        "    <profileDesc>\n"
        f'      <langUsage><language ident="{esc_attr(lang)}"/></langUsage>\n'
        "    </profileDesc>\n"
        "  </teiHeader>"
    )

    facsimile = (
        "  <facsimile>\n" + "\n".join(surfaces) + "\n  </facsimile>\n"
        if surfaces else ""
    )
    stand_off = (
        "  <standOff>\n    <listPerson>\n" + person_xml + "\n    </listPerson>\n  </standOff>\n"
        if persons else ""
    )

    tei = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<TEI xmlns="http://www.tei-c.org/ns/1.0">\n'
        f"{header}\n"
        f"{stand_off}{facsimile}  <text>\n"
        "    <body>\n"
        f'      <div type="document" n="{esc_attr(src.get("id") or "")}">\n'
        f"{body}\n"
        "      </div>\n"
        "    </body>\n"
        "  </text>\n"
        "</TEI>\n"
    )
    return xml_safe(tei, src.get("id") or "")


# --- Objekt-Export ----------------------------------------------------------

def output_suffix(enrich: bool, carry_notes: bool = False) -> str:
    # Jede Nicht-Default-Option schreibt in .enriched.tei.xml -> Default bleibt byte-identisch.
    return ".enriched.tei.xml" if (enrich or carry_notes) else ".tei.xml"


def export_object_tei(object_id: str, collection: str, *, enrich: bool = False, carry_notes: bool = False,
                      new: bool = False, dry_run: bool = False) -> str:
    """Bring the TEI of an object up to date. Returns the outcome of write_export()."""
    folder = results_dir_for(collection)
    path = folder / f"{object_id}{output_suffix(enrich, carry_notes)}"
    if not path.exists() and not new:
        return "missing"
    page_json = folder / f"{object_id}_page.json"
    if not page_json.exists():
        raise FileNotFoundError("kein Page-JSON, zuerst pipeline/export_page_json.py ausführen")
    if export_page_json.export_object(object_id, collection, dry_run=True) != "unchanged":
        raise ValueError("das Page-JSON ist veraltet, zuerst pipeline/export_page_json.py ausführen")
    tei = build_tei(read_json(page_json), enrich=enrich, carry_notes=carry_notes)
    return write_export(path, tei, new=new, dry_run=dry_run)


def main() -> int:
    parser = export_parser("TEI fuer teiCrafter, aus dem Page-JSON.")
    parser.add_argument("--enrich-markers", action="store_true",
                        help="Marker ([Stempel:], [...N...], [...], ~~x~~, {x}, WORT[?]) in TEI-Elemente "
                             "umwandeln, nach {id}.enriched.tei.xml. Mehrdeutiges bleibt Literal.")
    parser.add_argument("--carry-notes", action="store_true",
                        help="Seitennotizen des Modells als <note resp=\"#szd-htr-ai\"> an den <pb> haengen, "
                             "ebenfalls nach {id}.enriched.tei.xml.")
    args = parser.parse_args()
    export = functools.partial(export_object_tei, enrich=args.enrich_markers, carry_notes=args.carry_notes)
    return run_export(parser, export)


if __name__ == "__main__":
    sys.exit(main())
