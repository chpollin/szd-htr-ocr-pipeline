"""Text stays with its page on the way in and on export.

No API key, no scans and no model call: scans are stand-in files, and the model
answer is built from the scan names in the request.
"""

import json
import re
import xml.etree.ElementTree as ET

import config
import export_pagexml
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
    monkeypatch.setattr(config, "RESULTS_BASE", tmp_path)
    folder = config.results_dir_for(COLLECTION)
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
    (folder / f"{OBJECT_ID}_{MODEL}.json").write_text(
        json.dumps({"result": {"pages": pages}}), encoding="utf-8"
    )
    (folder / f"{OBJECT_ID}_layout.json").write_text(
        json.dumps({"pages": layout}), encoding="utf-8"
    )
    assert export_pagexml.export_object_pagexml(OBJECT_ID, COLLECTION, new=True) == "exported"
    assert texts == {
        n: ET.parse(folder / f"{OBJECT_ID}_page" / f"page_{n:03d}.xml").findtext(".//{*}Unicode") for n in texts
    }
