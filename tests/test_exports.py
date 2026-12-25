"""The exports show the state of the results, lose nothing and can be repeated.

Runs without the image backup, an API key or google.genai. The published files
are compared as they are; everything that writes works in a temporary results folder.
"""

import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import config
import export_mets
import export_page_json
import export_pagexml
import export_tei
import jsonschema
import publish
import pytest
from export_metadata import (
    PUBLIC_PAGE_NOTES,
    descriptive_metadata,
    export_parser,
    run_export,
    write_export,
)
from result_files import list_result_files, read_json

MODEL = "gemini-3.1-flash-lite-preview"
LETTERS = "korrespondenzen"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"


@pytest.fixture
def results(tmp_path, monkeypatch) -> Path:
    """Empty results folder, no image backup."""
    monkeypatch.setattr(config, "RESULTS_BASE", tmp_path / "results")
    monkeypatch.setattr(config, "BACKUP_ROOT", tmp_path / "no-backup")
    (tmp_path / "results").mkdir()
    return tmp_path / "results"


def _copy(repo_root: Path, results: Path, collection: str, object_id: str) -> Path:
    """Copy the files of a real object into the temporary results folder."""
    folder = config.results_dir_for(collection)
    source = repo_root / "results" / collection
    for suffix in (f"_{MODEL}.json", "_page.json", "_mets.xml", "_layout.json"):
        if (source / f"{object_id}{suffix}").exists():
            (folder / f"{object_id}{suffix}").write_bytes((source / f"{object_id}{suffix}").read_bytes())
    return folder


def _put(object_id: str, pages: list[dict], layout: list[dict] | None = None, images: int | None = None) -> Path:
    """Write a made-up result, and a layout if given. Returns the folder."""
    folder = config.results_dir_for(LETTERS)
    result = {
        "object_id": object_id, "collection": LETTERS, "group": "korrespondenz", "model": MODEL,
        "metadata": {
            "title": "Brief", "language": "Deutsch",
            "images": [f"https://gams.uni-graz.at/x/IMG.{n}" for n in range(1, (images or len(pages)) + 1)],
        },
        "result": {"pages": pages},
    }
    (folder / f"{object_id}_{MODEL}.json").write_text(json.dumps(result), encoding="utf-8")
    if layout is not None:
        (folder / f"{object_id}_layout.json").write_text(json.dumps({"pages": layout}), encoding="utf-8")
    return folder


def _page(number: int, text: str, kind: str = "content") -> dict:
    return {"page": number, "transcription": text, "notes": "", "type": kind}


def _layout_page(number: int, *regions: str) -> dict:
    return {
        "page": number, "image_filename": f"IMG_{number}.jpg", "image_width_px": 100, "image_height_px": 200,
        "regions": [
            {"id": r, "type": "paragraph", "bbox": [10, 10, 50, 50], "reading_order": n, "lines": 1}
            for n, r in enumerate(regions, 1)
        ],
    }


def _run(monkeypatch, export, *arguments: str, **options) -> int:
    monkeypatch.setattr(sys, "argv", ["export", *arguments])
    return run_export(export_parser("Test."), export, **options)


# --- Published files ---


@pytest.fixture(scope="module")
def published(repo_root) -> list[tuple[Path, str, dict]]:
    """Folder, id and result of every object that has exports."""
    objects = []
    for collection in config.COLLECTIONS:
        folder = repo_root / "results" / collection
        for path in list_result_files(folder):
            object_id = "_".join(path.stem.split("_")[:2])
            if (folder / f"{object_id}_page.json").exists():
                objects.append((folder, object_id, read_json(path)))
    assert len(objects) > 2000
    return objects


def test_published_page_json_shows_the_current_results(published):
    """After a correction or approval: python pipeline/export_page_json.py --all"""
    stale = []
    for folder, object_id, stored in published:
        export = read_json(folder / f"{object_id}_page.json")
        notes = PUBLIC_PAGE_NOTES.get((folder.name, object_id))
        expected = [
            (p["page"], p["transcription"], p.get("type", "content"),
             (p.get("notes") if notes is None else notes.get(p["page"])) or None)
            for p in stored["result"].get("pages", [])
        ]
        shown = [(p["page"], p["text"], p["type"], p.get("notes")) for p in export["pages"]]
        if shown != expected or any((stored.get(b) or None) != export.get(b) for b in ("review", "consult")):
            stale.append(object_id)
    assert not stale, f"{len(stale)} outdated Page-JSON, e.g. {stale[:5]}"


def test_published_mets_shows_the_current_page_types(published):
    """After a change of page types: python pipeline/export_mets.py --all"""
    stale = []
    for folder, object_id, stored in published:
        types = [p.get("type", "content") for p in stored["result"].get("pages", [])]
        types += ["content"] * (len(stored["metadata"]["images"]) - len(types))
        mets = (folder / f"{object_id}_mets.xml").read_text(encoding="utf-8")
        if re.findall('xlink:from="(.*?)"', mets) != ["U.1" if t == "content" else "U.2" for t in types]:
            stale.append(object_id)
    assert not stale, f"{len(stale)} outdated METS, e.g. {stale[:5]}"


# --- Nothing is lost without the backup ---

GAMS_OWNER = "Literaturarchiv Salzburg, https://stefanzweig.digital, CC-BY"


@pytest.mark.parametrize("object_id", ["o_szd.1079", "o_szd.263"])
def test_reexport_without_backup_changes_only_the_corrected_text(repo_root, results, object_id):
    """A letter, whose shelf mark and author only the exports know, and a work without rights."""
    collection = LETTERS if object_id == "o_szd.1079" else "werke"
    folder = _copy(repo_root, results, collection, object_id)
    page_json, mets = folder / f"{object_id}_page.json", folder / f"{object_id}_mets.xml"
    before, mets_before = read_json(page_json), ET.canonicalize(from_file=mets, strip_text=True)

    result_path = folder / f"{object_id}_{MODEL}.json"
    result = read_json(result_path)
    result["result"]["pages"][0]["transcription"] = "korrigiert"
    result["review"] = {"status": "approved", "reviewed_by": "Test", "reviewed_at": "2026-01-01T00:00:00+00:00"}
    result_path.write_text(json.dumps(result), encoding="utf-8")

    assert export_page_json.export_object(object_id, collection) == "exported"
    export_mets.export_object_mets(object_id, collection)
    after = read_json(page_json)
    assert after["source"] == before["source"]
    assert after["provenance"] == before["provenance"]
    assert after["pages"][0]["text"] == "korrigiert"
    assert after["pages"][1:] == before["pages"][1:]
    assert after["review"]["status"] == "approved"
    assert ET.canonicalize(from_file=mets, strip_text=True) == mets_before
    if collection == LETTERS:
        assert after["source"]["descriptive_metadata"]["rights"] == GAMS_OWNER
        assert f"<dv:owner>{GAMS_OWNER}</dv:owner>" in mets.read_text(encoding="utf-8")
        assert "<mods:shelfLocator>SZ-LAS/B3.1</mods:shelfLocator>" in mets.read_text(encoding="utf-8")


@pytest.mark.parametrize("object_id", ["o_szd.263", "o_szd.947"])
def test_no_licence_where_gams_names_no_owner(repo_root, object_id):
    for path in (repo_root / "results" / "werke").glob(f"{object_id}_*"):
        if path.is_file():
            assert "CC-BY" not in path.read_text(encoding="utf-8"), path.name


def test_licence_without_a_rights_holder_in_the_backup_is_not_taken_over(results, monkeypatch, tmp_path):
    item = tmp_path / "backup" / config.COLLECTIONS["werke"]["subdir"] / "o_szd.263"
    item.mkdir(parents=True)
    (item / "metadata.json").write_text('{"title": "T", "rights": "CC-BY"}', encoding="utf-8")
    monkeypatch.setattr(config, "BACKUP_ROOT", tmp_path / "backup")
    assert "rights" not in descriptive_metadata("o_szd.263", "werke", {})


def test_first_export_needs_new_and_claims_no_rights(results, monkeypatch, capsys):
    folder = _put("o_szd.99999", [_page(1, "Text")])
    for export, name in (
        (export_page_json.export_object, "o_szd.99999_page.json"),
        (export_mets.export_object_mets, "o_szd.99999_mets.xml"),
    ):
        assert _run(monkeypatch, export, "-c", LETTERS) == 1
        assert not (folder / name).exists()
        assert _run(monkeypatch, export, "-c", LETTERS, "--new") == 0
        assert "Rechte" in capsys.readouterr().err
        assert "CC-BY" not in (folder / name).read_text(encoding="utf-8")


# --- Repeatable ---


def test_a_second_run_writes_the_same_bytes(repo_root, results):
    _copy(repo_root, results, LETTERS, "o_szd.1079")

    def run() -> dict[str, bytes]:
        for export in (
            export_page_json.export_object, export_pagexml.export_object_pagexml,
            export_mets.export_object_mets, export_tei.export_object_tei,
        ):
            export("o_szd.1079", LETTERS, new=True)
        return {p.name: p.read_bytes() for p in results.rglob("*") if p.is_file()}

    first = run()
    # Without the comparison in write_export() a second run would hide a changing content.
    for path in results.rglob("*"):
        if path.is_file() and path.name in first and path.suffix == ".xml":
            path.write_bytes(first[path.name] + b"\n")
    assert run() == first


# --- Command line ---


def test_all_works_without_backup_and_reports_failure(repo_root, results, monkeypatch):
    exports = (export_page_json.export_object, export_mets.export_object_mets, export_pagexml.export_object_pagexml)
    for export in exports:
        assert _run(monkeypatch, export, "--all") == 1, "nothing found must not look like success"

    folder = _copy(repo_root, results, LETTERS, "o_szd.1079")
    for export in exports:
        assert _run(monkeypatch, export, "--all", "--new") == 0
    assert (folder / "o_szd.1079_page" / "page_001.xml").exists()

    # One unreadable export ends in a failure, but the other object is still written.
    _put("o_szd.99999", [_page(1, "Text")])
    (folder / "o_szd.1079_page.json").write_text("{", encoding="utf-8")
    assert _run(monkeypatch, export_page_json.export_object, "--all", "--new") == 1
    assert (folder / "o_szd.99999_page.json").exists()

    with pytest.raises(SystemExit) as error:
        _run(monkeypatch, export_page_json.export_object, "-c", "briefe")
    assert error.value.code == 2


def test_exporters_load_without_the_model_library():
    """An editor's machine has no google.genai."""
    code = (
        "import sys; sys.modules['google'] = None\n"
        "import export_page_json, export_mets, export_pagexml, export_tei\n"
        "assert 'transcribe' not in sys.modules"
    )
    pipeline = Path(export_mets.__file__).parent
    subprocess.run([sys.executable, "-c", code], cwd=pipeline, check=True, timeout=60)


# --- Schema ---


def test_schema_covers_every_review_state(repo_root):
    schema = read_json(repo_root / "schemas" / "page-json-v0.2.json")
    page_json = {
        "page_json": "0.2",
        "source": {"id": "o_szd.1", "title": "T", "language": "de"},
        "provenance": {"model": "m"},
        "pages": [],
        "consult": [{"page_position": 1, "note": "?", "requested_by": "A", "requested_at": "2026-01-01T00:00:00Z"}],
    }
    time = "2026-01-01T00:00:00Z"
    for review in (
        {"status": "gt_verified", "reviewed_by": "A", "reviewed_at": time},
        {"status": "approved", "previous_status": "gt_verified", "corrected_at": time},
        {"status": "approved", "before_approval": {"status": "agent_verified", "agent_model": "m"}},
    ):
        jsonschema.validate(page_json | {"review": review}, schema)
    for wrong in ({"review": {"status": "checked"}}, {"consult": [{"note": "?"}]}):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(page_json | wrong, schema)


def test_queries_are_exported(results):
    folder = _put("o_szd.99999", [_page(1, "Text")])
    path = folder / f"o_szd.99999_{MODEL}.json"
    consult = [{"page_position": 1, "note": "?", "requested_by": "A", "requested_at": "2026-01-01T00:00:00Z"}]
    path.write_text(json.dumps(read_json(path) | {"consult": consult}), encoding="utf-8")
    export_page_json.export_object("o_szd.99999", LETTERS, new=True)
    assert read_json(folder / "o_szd.99999_page.json")["consult"] == consult


# --- Difficult content ---


def test_character_forbidden_in_xml(results, capsys):
    folder = _put("o_szd.99999", [_page(1, "vor\x08nach")], [_layout_page(1, "r1")])
    export_page_json.export_object("o_szd.99999", LETTERS, new=True)
    export_pagexml.export_object_pagexml("o_szd.99999", LETTERS, new=True)
    export_tei.export_object_tei("o_szd.99999", LETTERS, new=True)
    assert "U+FFFD" in capsys.readouterr().err
    for path in (folder / "o_szd.99999_page" / "page_001.xml", folder / "o_szd.99999.tei.xml"):
        assert "vor\ufffdnach" in "".join(ET.parse(path).getroot().itertext())


def test_page_xml_keeps_the_text_of_pages_without_regions(results):
    folder = _put(
        "o_szd.99999",
        [_page(1, "mit Region"), _page(2, "ohne Region"), _page(3, "ohne Layout"), _page(4, "", "blank")],
        [_layout_page(1, "r1"), _layout_page(2)],
    )
    export_pagexml.export_object_pagexml("o_szd.99999", LETTERS, new=True)
    files = sorted((folder / "o_szd.99999_page").glob("*.xml"))
    assert [ET.parse(p).findtext(".//{*}Unicode") for p in files] == ["mit Region", "ohne Region", "ohne Layout"]
    root = ET.parse(files[1]).getroot()
    assert root.find(".//{*}Coords").get("points") == "0,0 100,0 100,200 0,200"
    assert [e.tag.split("}")[1] for e in root.find("{*}Metadata")][:3] == ["Creator", "Created", "LastChange"]


def test_page_xml_keeps_every_line_and_the_place_of_each_region(results):
    """The regions stand in the layout file in another order than they are read."""
    layout = _layout_page(1, "second", "first")
    second, first = layout["regions"]
    second.update(reading_order=2, bbox=[10, 50, 60, 25])
    first.update(reading_order=1, bbox=[20, 5, 30, 10])
    lines = [f"Zeile {n}" for n in range(1, 6)]
    folder = _put("o_szd.99999", [_page(1, "\n".join(lines))], [layout])
    export_pagexml.export_object_pagexml("o_szd.99999", LETTERS, new=True)
    root = ET.parse(folder / "o_szd.99999_page" / "page_001.xml").getroot()

    order = sorted(root.iter(f"{{{export_pagexml.PAGE_NS}}}RegionRefIndexed"), key=lambda r: int(r.get("index")))
    assert [r.get("regionRef") for r in order] == ["first", "second"]
    regions = {r.get("id"): r for r in root.iter(f"{{{export_pagexml.PAGE_NS}}}TextRegion")}
    texts = [regions[r.get("regionRef")].findtext(".//{*}Unicode") for r in order]
    assert all(texts) and "\n".join(texts).split("\n") == lines
    # Percent of an image of 100 x 200 pixels.
    assert {k: r.find("{*}Coords").get("points") for k, r in regions.items()} == {
        "first": "20,10 50,10 50,30 20,30", "second": "10,100 70,100 70,150 10,150",
    }


def test_page_xml_of_a_vanished_page_is_removed(results):
    folder = _put("o_szd.99999", [_page(1, "a"), _page(2, "b")], [_layout_page(1, "r1"), _layout_page(2, "r1")])
    export_pagexml.export_object_pagexml("o_szd.99999", LETTERS, new=True)
    _put("o_szd.99999", [_page(1, "a")], [_layout_page(1, "r1")])
    assert export_pagexml.export_object_pagexml("o_szd.99999", LETTERS) == "exported"
    assert [p.name for p in (folder / "o_szd.99999_page").iterdir()] == ["page_001.xml"]


def test_pages_with_the_same_number_stay_apart(results):
    folder = _put(
        "o_szd.99999",
        [_page(1, "eins"), _page(1, "zwei"), _page(2, "", "blank")],
        [_layout_page(1, "r1"), _layout_page(2, "r1"), _layout_page(3)],
    )
    for export in (
        export_page_json.export_object, export_pagexml.export_object_pagexml,
        export_mets.export_object_mets, export_tei.export_object_tei,
    ):
        assert export("o_szd.99999", LETTERS, new=True) == "exported"

    texts = [ET.parse(p).findtext(".//{*}Unicode") for p in sorted((folder / "o_szd.99999_page").glob("*.xml"))]
    assert texts == ["eins", "zwei", None]

    tei = ET.parse(folder / "o_szd.99999.tei.xml").getroot()
    ids = [e.get(XML_ID) for e in tei.iter() if e.get(XML_ID)]
    assert len(ids) == len(set(ids))
    scans = {s.get(XML_ID): s.find("{*}graphic").get("url") for s in tei.iter("{http://www.tei-c.org/ns/1.0}surface")}
    breaks = list(tei.iter("{http://www.tei-c.org/ns/1.0}pb"))
    assert [scans[pb.get("facs")[1:]][-1] for pb in breaks] == ["1", "2", "3"]
    assert [pb.get("n") for pb in breaks] == ["1", "1", "2"]

    mets = ET.parse(folder / "o_szd.99999_mets.xml").getroot()
    assert [e.get("{http://www.w3.org/1999/xlink}from") for e in mets.findall(".//{*}smLink")] == ["U.1", "U.1", "U.2"]


def test_person_with_two_roles_is_listed_once(repo_root):
    page_json = read_json(repo_root / "results" / "aufsatzablage" / "o_szd.2433_page.json")
    assert len(page_json["source"]["descriptive_metadata"]["creator"]) == 2
    root = ET.fromstring(export_tei.build_tei(page_json))
    assert len(root.findall(".//{*}standOff//{*}person")) == 1


def test_tei_is_not_made_from_an_outdated_page_json(repo_root, results):
    folder = _copy(repo_root, results, "lebensdokumente", "o_szd.161")
    export_page_json.export_object("o_szd.161", "lebensdokumente")
    path = folder / f"o_szd.161_{MODEL}.json"
    data = read_json(path)
    data["result"]["pages"][0]["transcription"] = "korrigiert"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="veraltet"):
        export_tei.export_object_tei("o_szd.161", "lebensdokumente", new=True)
    export_page_json.export_object("o_szd.161", "lebensdokumente")
    export_tei.export_object_tei("o_szd.161", "lebensdokumente", new=True)
    assert "korrigiert" in (folder / "o_szd.161.tei.xml").read_text(encoding="utf-8")


def test_publish_notices_a_correction_made_meanwhile(results, monkeypatch, capsys):
    folder = _put("o_szd.1", [_page(1, "alt")])
    monkeypatch.setattr(publish, "RESULTS_BASE", results)
    monkeypatch.setattr(publish, "COLLECTIONS", [LETTERS])
    path = folder / f"o_szd.1_{MODEL}.json"

    def run(*args, **kwargs):
        os.utime(path, ns=(1, 1))
        return subprocess.CompletedProcess([], 0)

    monkeypatch.setattr(publish.subprocess, "run", run)
    assert publish.main() == 1
    assert "noch einmal" in capsys.readouterr().err
    assert publish.main() == 0


def test_interrupted_write_keeps_the_old_file(tmp_path, monkeypatch):
    path = tmp_path / "export.xml"
    path.write_text("alt", encoding="utf-8")
    with pytest.raises(UnicodeEncodeError):
        write_export(path, "neu \ud800", new=False, dry_run=False)

    def fail(*_):
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(OSError, match="disk full"):
        write_export(path, "neu", new=False, dry_run=False)
    assert path.read_text(encoding="utf-8") == "alt"
    assert list(tmp_path.iterdir()) == [path]
