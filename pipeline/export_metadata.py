"""Shared part of the exporters: descriptive metadata, writing, command line.

Every exporter builds the complete content of its file from the result file, the
layout and the TEI metadata, and replaces the file only if that content differs.
A run therefore refreshes exactly the outdated exports, and a second run changes
nothing. An object without an export is reported and written only with --new,
because publishing it presupposes that its rights are settled.

The rights statement of an export is the owner GAMS names in its METS of the
object. Where GAMS names none, the export names none either.

The local image backup is optional. What only its metadata.json knows (for
letters the shelf mark and the author) is taken over from the existing exports
where the backup is missing.

It also holds the documented exceptions of single objects.
"""

import argparse
import functools
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path

import config
from config import COLLECTIONS, DATA_DIR, results_dir_for
from result_files import find_result_file, list_result_files, read_json
from tei_context import NS, _extract_full_metadata

METS = "{http://www.loc.gov/METS/}"
MODS = "{http://www.loc.gov/mods/v3}"
DV = "{http://dfg-viewer.de/}"

# Keep the published notes from the audited 2215 export (1341eb6). For this
# object, missing entries also suppress notes from the internal HTR source.
PUBLIC_PAGE_NOTES = {
    ("aufsatzablage", "o_szd.2215"): {
        1: (
            'Die handschriftliche Annotation links oben wurde nicht transkribiert, '
            'da sie nur aus Strichen/Kritzeleien besteht. Der handschriftliche Text '
            'über dem Foto ist teilweise durch das Foto selbst und die Überlagerung '
            'unleserlich.'
        ),
        2: (
            'Der Text ist ein fortlaufender Zeitungsartikel. Die Trennung in zwei '
            'Spalten wurde beibehalten.'
        ),
        3: (
            'Dies ist eine Wiederholung von Ausschnitten aus Seite 2, bedingt durch '
            'die Platzierung auf der Farbkarte/Grauskala-Vorlage.'
        ),
    },
}

# Page-text fingerprint and scope of the recorded status in the audited export.
REVIEW_SCOPES = {
    ("aufsatzablage", "o_szd.2215", "approved"): (
        "a58838eecafae1971884ed814e5bf8b1acdb775607d273ad7725c0683a11b84b",
        "The recorded approval concerns the printed text. "
        "The reproduced manuscript contains unresolved or obscured passages.",
    ),
}


def page_text_sha256(pages: list[dict]) -> str:
    """Hash the ordered page numbers and exact transcription strings."""
    page_text = [(page["page"], page.get("text", "")) for page in pages]
    serialized = json.dumps(page_text, ensure_ascii=False, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


# --- Sources of an export ---

def load_result_and_layout(object_id: str, collection: str) -> tuple[dict, dict | None]:
    """Result file and, if there is one, layout file of an object."""
    folder = results_dir_for(collection)
    result_path = find_result_file(folder, object_id)
    if result_path is None:
        raise FileNotFoundError("kein Transkriptionsergebnis, zuerst pipeline/transcribe.py ausführen")
    layout_path = folder / f"{object_id}_layout.json"
    return read_json(result_path), read_json(layout_path) if layout_path.exists() else None


@functools.cache
def _tei_entries(tei_file: Path) -> dict[str, ET.Element]:
    """Catalogue entries of a TEI file by PID. The first entry of a PID counts."""
    entries: dict[str, ET.Element] = {}
    for bibl in ET.parse(tei_file).getroot().findall(".//tei:biblFull", NS):
        pid = bibl.find('.//tei:altIdentifier/tei:idno[@type="PID"]', NS)
        if pid is not None and pid.text:
            entries.setdefault(pid.text, bibl)
    return entries


def _previous_values(object_id: str, collection: str) -> dict:
    """What the existing Page-JSON and METS of an object say about it."""
    folder = results_dir_for(collection)
    values: dict = {}
    page_json = folder / f"{object_id}_page.json"
    if page_json.exists():
        source = read_json(page_json)["source"]
        descriptive = source.get("descriptive_metadata", {})
        values = {
            "title": source["title"],
            "language": source["language"],
            "signature": source.get("shelfmark"),
            "creators": descriptive.get("creator"),
            "rights": descriptive.get("rights"),
        }
    mets = folder / f"{object_id}_mets.xml"
    if mets.exists():
        root = ET.parse(mets).getroot()
        creators = []
        for name in root.iter(f"{MODS}name"):
            creator = {
                "name": (name.findtext(f"{MODS}displayForm") or "").strip(),
                "role": name.findtext(f"{MODS}role/{MODS}roleTerm"),
                "gnd": name.findtext(f"{MODS}nameIdentifier"),
            }
            creators.append({k: v for k, v in creator.items() if v})
        values |= _filled({
            "title": root.findtext(f".//{MODS}titleInfo/{MODS}title"),
            "language": root.findtext(f".//{MODS}languageTerm[@type='text']"),
            "signature": root.findtext(f".//{MODS}shelfLocator"),
            "creators": creators,
            "rights": root.findtext(f".//{MODS}accessCondition"),
            "owner": root.findtext(f".//{DV}owner"),
        })
    return _filled(values)


def _filled(values: dict) -> dict:
    return {k: v for k, v in values.items() if v}


def descriptive_metadata(object_id: str, collection: str, result: dict) -> dict:
    """Descriptive metadata of an object; the more authoritative source prevails.

    In ascending order: existing exports, result file, metadata.json of the
    image backup, TEI catalogue. Nothing is guessed: a field without a source is absent.
    "catalogue" holds the TEI entry alone, empty if there is none.
    """
    stored = result.get("metadata") or {}
    values = _previous_values(object_id, collection)
    values |= _filled({k: stored.get(k) for k in ("title", "language", "signature")})

    backup = config.BACKUP_ROOT / COLLECTIONS[collection]["subdir"] / object_id / "metadata.json"
    if backup.exists():
        data = read_json(backup)
        author = data.get("author")
        values |= _filled({
            "title": data.get("title") or data.get("label"),
            "language": data.get("language"),
            "signature": data.get("signature"),
            "creators": [{"name": author.strip(), "role": "author"}] if author else None,
            "owner": data.get("owner"),
        })
        # The backup shortens the statement to the licence, so it only fills a gap.
        values |= _filled({"rights": values.get("rights") or data.get("rights")})
    if values.get("owner"):
        values["rights"] = values["owner"]

    entry = _tei_entries(DATA_DIR / COLLECTIONS[collection]["tei"]).get(object_id.replace("o_szd.", "o:szd."))
    catalogue = _filled(_extract_full_metadata(entry)) if entry is not None else {}
    values |= catalogue
    values["catalogue"] = catalogue
    # The catalogue breaks long titles over several indented lines.
    values["title"] = " ".join(values.get("title", "").split())
    return values


_LANGUAGE_CODES = {
    "deutsch": "de", "german": "de",
    "englisch": "en", "english": "en",
    "französisch": "fr", "franzoesisch": "fr", "french": "fr",
    "italienisch": "it", "italian": "it",
    "spanisch": "es", "spanish": "es",
    "jiddisch": "yi", "yiddish": "yi",
    "finnisch": "fi", "finnish": "fi",
    "tschechisch": "cs", "czech": "cs",
}


def language_code(name: str | None) -> str:
    """ISO 639 code of a catalogue language such as "Deutsch (?)", "und" if unknown."""
    key = re.sub(r"\s*\(?\?\)?\s*$", "", name or "").strip().lower()
    if re.fullmatch("[a-z]{2,3}", key):
        return key
    return _LANGUAGE_CODES.get(key, "und")


# --- Writing ---

_XML_INVALID = re.compile("[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")


def warn(object_id: str, message: str) -> None:
    print(f"  WARNUNG {object_id}: {message}", file=sys.stderr)


def xml_safe(content: str, object_id: str) -> str:
    """Replace characters that XML 1.0 forbids, because one of them makes the file unreadable."""
    content, count = _XML_INVALID.subn("\ufffd", content)
    if count:
        warn(object_id, f"{count} in XML unzulässige Zeichen durch U+FFFD ersetzt")
    return content


def xml_document(root: ET.Element, object_id: str) -> str:
    ET.indent(root, space="  ")
    return xml_safe("<?xml version='1.0' encoding='utf-8'?>\n" + ET.tostring(root, encoding="unicode"), object_id)


def write_export(path: Path, content: str, *, new: bool, dry_run: bool) -> str:
    """Replace an export if its content differs. Returns exported, unchanged or missing.

    A write that breaks off leaves the old file. Line endings do not count as a
    difference, since Git may have converted them on checkout.
    """
    if path.exists():
        if path.read_bytes().replace(b"\r\n", b"\n") == content.replace("\r\n", "\n").encode("utf-8"):
            return "unchanged"
    elif not new:
        return "missing"
    if not dry_run:
        path.parent.mkdir(exist_ok=True)
        temporary = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        try:
            temporary.write_text(content, encoding="utf-8", newline="")
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
    return "exported"


def warn_missing_fields(object_id: str, values: dict) -> None:
    """Name what a first export has to leave out because no source knows it."""
    labels = {
        "rights": "Rechte", "title": "Titel", "signature": "Signatur",
        "creators": "Person", "language": "Sprache",
    }
    if missing := [label for key, label in labels.items() if not values.get(key)]:
        warn(object_id, f"Erstexport ohne {', '.join(missing)} (keine Quelle nennt diese Angaben)")


# --- Command line ---

def export_parser(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=f"{description} Erneuert die Exporte, deren Inhalt nicht mehr stimmt."
    )
    parser.add_argument("object_id", nargs="?", help="einzelnes Objekt, z.B. o_szd.100 (verlangt -c)")
    parser.add_argument("-c", "--collection", choices=COLLECTIONS, help="Sammlung")
    parser.add_argument("--all", action="store_true", help="alle Sammlungen")
    parser.add_argument("--new", action="store_true",
                        help="auch Objekte ohne bisherigen Export schreiben (vorher Rechte klären)")
    parser.add_argument("--dry-run", action="store_true", help="nur berichten, nichts schreiben")
    return parser


def _object_ids(collection: str) -> list[str]:
    paths = list_result_files(results_dir_for(collection))
    return ["_".join(path.stem.split("_")[:2]) for path in paths]


def run_export(
    parser: argparse.ArgumentParser,
    export: Callable[..., str],
    *,
    applies: Callable[[str, str], bool] = lambda object_id, collection: True,
) -> int:
    """Export the requested objects and report the outcome. Returns the exit code.

    A failure ends neither the run nor stays silent. applies() narrows a run over
    a collection to the objects the exporter can handle.
    """
    args = parser.parse_args()
    if args.object_id:
        if not args.collection:
            parser.error("ein einzelnes Objekt verlangt -c SAMMLUNG")
        objects = [(args.object_id, args.collection)]
    elif args.all or args.collection:
        collections = COLLECTIONS if args.all else [args.collection]
        objects = [(o, c) for c in collections for o in _object_ids(c) if applies(o, c)]
    else:
        parser.error("Objekt mit -c, eine Sammlung mit -c oder --all angeben")

    if not objects:
        print("FEHLER: keine Objekte gefunden", file=sys.stderr)
        return 1

    outcomes: Counter[str] = Counter()
    for object_id, collection in objects:
        try:
            outcome = export(object_id, collection, new=args.new, dry_run=args.dry_run)
        except Exception as error:  # one broken object must not stop the others
            outcome = "failed"
            print(f"  FEHLER {object_id}: {type(error).__name__}: {error}", file=sys.stderr)
        outcomes[outcome] += 1
        if outcome == "exported":
            print(f"  {collection}/{object_id}")

    verb = "zu erneuern" if args.dry_run else "geschrieben"
    print(f"{outcomes['exported']} {verb}, {outcomes['unchanged']} unverändert, {outcomes['failed']} fehlgeschlagen")
    if outcomes["missing"]:
        print(f"{outcomes['missing']} Objekte ohne bisherigen Export ausgelassen (mit --new anlegen, vorher Rechte klären)")
    return 1 if outcomes["failed"] or outcomes["missing"] == len(objects) else 0
