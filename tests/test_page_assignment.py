"""Text stays with its page on the way in, on export and on import of corrections.

No API key, no scans and no model call: scans are stand-in files, and the model
answer is built from the scan names in the request.
"""

import json
import re
import xml.etree.ElementTree as ET

import pytest

import export_pagexml
import import_reviews
import transcribe

COLLECTION = "lebensdokumente"
OBJECT_ID = "o_szd.9001"
MODEL = "gemini-3.1-flash-lite-preview"


def _page(number: int, text: str, kind: str = "content") -> dict:
    return {"page": number, "transcription": text, "notes": "", "type": kind}


# --- transcribe.py: scans in, page numbers out ---


def test_scans_are_read_in_numerical_order(tmp_path, monkeypatch):
    monkeypatch.setattr(transcribe, "BACKUP_ROOT", tmp_path)
    folder = tmp_path / transcribe.COLLECTIONS[COLLECTION]["subdir"] / OBJECT_ID / "images"
    folder.mkdir(parents=True)
    for number in (1, 2, 10, 11):
        (folder / f"IMG_{number}.jpg").write_bytes(b"")
    names = [name for name, _ in transcribe.load_images(OBJECT_ID, COLLECTION)]
    assert names == ["IMG_1.jpg", "IMG_2.jpg", "IMG_10.jpg", "IMG_11.jpg"]


def test_page_numbers_follow_the_scans_over_all_chunks(monkeypatch):
    """Four chunks: answered, unreadable and retried in parts, failed, answered."""

    def answer(client, parts, object_id, label=""):
        scans = [
            p[1:-5] for p in parts if isinstance(p, str) and re.fullmatch(r"\[IMG_\d+\.jpg\]", p)
        ]
        if scans[0] == "IMG_13":
            return None, False
        # The model numbers every answer from 1; only the first six-page answer for 7-12 is empty.
        pages = [] if scans == [f"IMG_{n}" for n in range(7, 13)] else scans
        return json.dumps({"pages": [_page(n, s) for n, s in enumerate(pages, 1)]}), True

    monkeypatch.setattr(transcribe, "_call_api", answer)
    images = [(f"IMG_{n}.jpg", b"") for n in range(1, 21)]
    merged = transcribe._transcribe_chunked(None, images, "", "", OBJECT_ID, 6, 0)
    assert [(p["page"], p["transcription"]) for p in merged["pages"]] == [
        (n, "" if 13 <= n <= 18 else f"IMG_{n}") for n in range(1, 21)
    ]


# --- export_pagexml.py ---


def test_page_xml_holds_the_text_of_its_page(tmp_path, monkeypatch):
    monkeypatch.setattr(export_pagexml, "results_dir_for", lambda _: tmp_path)
    texts = {1: "erste Seite", 3: "dritte Seite", 4: "vierte Seite"}
    pages = [
        _page(1, texts[1]),
        _page(2, "", "color_chart"),
        _page(3, texts[3]),
        _page(4, texts[4]),
    ]
    layout = [
        {"page": n, "regions": [{"id": "r1", "type": "paragraph", "lines": 1}]} for n in texts
    ]
    (tmp_path / f"{OBJECT_ID}_{MODEL}.json").write_text(
        json.dumps({"result": {"pages": pages}}), encoding="utf-8"
    )
    (tmp_path / f"{OBJECT_ID}_layout.json").write_text(
        json.dumps({"pages": layout}), encoding="utf-8"
    )
    _, folder = export_pagexml.export_object_pagexml(OBJECT_ID, COLLECTION)
    assert texts == {
        n: ET.parse(folder / f"page_{n:03d}.xml").findtext(".//{*}Unicode") for n in texts
    }


# --- import_reviews.py ---


@pytest.fixture
def result_file(tmp_path, monkeypatch):
    """A colour chart before the text and the number 121 twice, as in o_szd.351."""
    monkeypatch.setattr(import_reviews, "RESULTS_BASE", tmp_path)
    path = tmp_path / COLLECTION / f"{OBJECT_ID}_{MODEL}.json"
    path.parent.mkdir()
    pages = [
        _page(120, "", "color_chart"),
        _page(121, "Erste"),
        _page(121, "Zweite"),
        _page(122, "Dritte"),
    ]
    path.write_text(json.dumps({"result": {"pages": pages}}), encoding="utf-8")
    return path


def _export(*pages: dict) -> dict:
    return {
        "source": "szd-htr-viewer",
        "object_id": OBJECT_ID,
        "collection": COLLECTION,
        "model": MODEL,
        "pages": [{"notes": "", **page} for page in pages],
    }


@pytest.mark.parametrize("position, number", [(2, 121), (3, 121), (4, 122)])
def test_imported_correction_lands_on_its_page(result_file, position, number):
    expected = ["", "Erste", "Zweite", "Dritte"]
    machine_text = expected[position - 1]
    expected[position - 1] = "korrigiert"
    export = _export(
        {"page": number, "page_position": position, "transcription": "korrigiert", "edited": True}
    )
    import_reviews.import_regular_edit(export, reviewer="test-reviewer", dry_run=False)
    pages = json.loads(result_file.read_text(encoding="utf-8"))["result"]["pages"]
    assert [p["transcription"] for p in pages] == expected
    assert pages[position - 1]["transcription_llm"] == machine_text


def test_import_refuses_an_ambiguous_page_number(result_file):
    """Exports from before page_position name the number only."""
    before = result_file.read_bytes()
    export = _export({"page": 121, "transcription": "korrigiert", "edited": True})
    with pytest.raises(ValueError, match="Mehrdeutige Seitennummer 121"):
        import_reviews.import_regular_edit(export, reviewer="test-reviewer", dry_run=False)
    assert result_file.read_bytes() == before
