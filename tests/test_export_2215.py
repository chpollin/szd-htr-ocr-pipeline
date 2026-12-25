"""Regression checks for the documented review scope and public notes of SZD 2215.

The scope holds for one exact text, so 2215 comes from a copy of that state in
tests/fixtures. The control is the current published object.
"""

import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import jsonschema
import pytest
from pytest import MonkeyPatch

import config
import export_page_json
import export_tei
from reviewer import reviewer_recorded

COLLECTION = "aufsatzablage"
FIXTURE = Path(__file__).parent / "fixtures" / "o_szd.2215"
MODEL = "gemini-3.1-flash-lite-preview"
TEI = {"tei": "http://www.tei-c.org/ns/1.0"}
REVIEW_NOTE = ".//tei:notesStmt/tei:note[@type='review-scope']"


def read_json(path: Path) -> dict:
    """Read a UTF-8 export or fixture."""
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("object_id", ["o_szd.2215", "o_szd.2214"])
def test_forced_export_replays(
    object_id: str, repo_root: Path, tmp_path: Path, monkeypatch: MonkeyPatch,
) -> None:
    """Re-export the documented case and a control twice with real inputs."""
    published = FIXTURE if object_id == "o_szd.2215" else repo_root / "results" / COLLECTION
    results = tmp_path / "results"
    scratch = results / COLLECTION
    scratch.mkdir(parents=True)
    backup = tmp_path / "backup"
    backup_item = backup / config.COLLECTIONS[COLLECTION]["subdir"] / object_id
    backup_item.mkdir(parents=True)

    raw_name = f"{object_id}_{MODEL}.json"
    for name in (raw_name, f"{object_id}_layout.json"):
        shutil.copyfile(published / name, scratch / name)
    raw = read_json(scratch / raw_name)
    expected = read_json(published / f"{object_id}_page.json")
    schema = read_json(repo_root / "schemas" / "page-json-v0.2.json")

    # Recreate the backup from the public fixture. The rights come from its owner field.
    rights = expected["source"]["descriptive_metadata"]["rights"]
    (backup_item / "metadata.json").write_text(json.dumps({"owner": rights}), encoding="utf-8")
    monkeypatch.setattr(config, "RESULTS_BASE", results)
    monkeypatch.setattr(config, "BACKUP_ROOT", backup)

    prior_replay = None
    for _ in range(2):
        outcome = "exported" if prior_replay is None else "unchanged"
        assert export_page_json.export_object(object_id, COLLECTION, new=True) == outcome
        assert export_tei.export_object_tei(object_id, COLLECTION, new=True) == outcome
        assert export_tei.export_object_tei(object_id, COLLECTION, new=True, enrich=True) == outcome
        page_path = scratch / f"{object_id}_page.json"
        plain = scratch / f"{object_id}.tei.xml"
        enriched = scratch / f"{object_id}.enriched.tei.xml"
        page_json = read_json(page_path)
        jsonschema.validate(page_json, schema)
        assert page_json["review"] == raw["review"]

        if object_id == "o_szd.2215":
            assert all(
                page.get("notes") == reference.get("notes")
                for page, reference in zip(page_json["pages"], expected["pages"], strict=True)
            ), "SZD 2215 exported a note outside the documented public projection"
            assert "Uhu" in page_json["pages"][0]["text"]
            for output in (plain, enriched):
                tree = ET.fromstring(output.read_bytes())
                assert tree.find(REVIEW_NOTE, TEI) is not None
                expected_tei = (published / output.name).read_bytes().replace(b"\r\n", b"\n")
                assert output.read_bytes() == expected_tei
            enriched_tree = ET.fromstring(enriched.read_bytes())
            assert enriched_tree.find(".//tei:unclear", TEI) is not None
            assert enriched_tree.find(".//tei:gap", TEI) is not None
        else:
            assert all(
                page.get("notes") == original.get("notes")
                for page, original in zip(
                    page_json["pages"], raw["result"]["pages"], strict=True,
                )
            ), "The control no longer passes through the raw page notes"
            for output in (plain, enriched):
                tree = ET.fromstring(output.read_bytes())
                assert tree.find(REVIEW_NOTE, TEI) is None
                statement = tree.findtext(".//tei:publicationStmt/tei:p", namespaces=TEI)
                note = "" if reviewer_recorded(raw["review"]) else ", reviewer not recorded"
                assert f"transcription {raw['review']['status']}{note}." in statement

        # A first export states no time, because the result file records none.
        assert "created_at" not in page_json["provenance"]
        if object_id == "o_szd.2215":
            assert page_json == {
                **expected,
                "provenance": {
                    key: value for key, value in expected["provenance"].items()
                    if key != "created_at"
                },
            }
        replay = (page_json, plain.read_bytes(), enriched.read_bytes())
        if prior_replay is not None:
            assert replay == prior_replay
        prior_replay = replay


def test_2215_scope_requires_recorded_approval() -> None:
    """A 2215 transcription without recorded approval cannot inherit the scope."""
    page_json = read_json(FIXTURE / "o_szd.2215_page.json")
    del page_json["review"]
    tree = ET.fromstring(export_tei.build_tei(page_json))
    assert tree.find(REVIEW_NOTE, TEI) is None
    statement = tree.findtext(".//tei:publicationStmt/tei:p", namespaces=TEI)
    assert "transcription unreviewed." in statement


def test_2215_scope_requires_matching_transcription() -> None:
    """A different word on the same page invalidates the documented scope."""
    page_json = read_json(FIXTURE / "o_szd.2215_page.json")
    assert page_json["review"]["status"] == "approved"
    text = page_json["pages"][0]["text"]
    assert "Uhu" in text
    page_json["pages"][0]["text"] = text.replace("Uhu", "Eule", 1)
    tree = ET.fromstring(export_tei.build_tei(page_json))
    assert tree.find(REVIEW_NOTE, TEI) is None
    statement = tree.findtext(".//tei:publicationStmt/tei:p", namespaces=TEI)
    assert "recorded transcription status: approved (scope not established" in statement
