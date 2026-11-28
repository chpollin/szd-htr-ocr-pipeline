"""Regression for scan-ID coverage independent of aggregate page counts."""

import json
from pathlib import Path

from audit_scan_inventory import METS, SOURCES, audit


def test_audit_keeps_missing_scans_and_repeatable_sample(tmp_path: Path) -> None:
    """A replacement scan can preserve the count while breaking physical alignment."""
    backup = tmp_path / "backup"
    results = tmp_path / "results"
    catalogues = tmp_path / "catalogues"
    catalogues.mkdir()
    for collection, folder, catalogue in SOURCES:
        (backup / folder).mkdir(parents=True)
        (results / collection).mkdir(parents=True)
        (catalogues / catalogue).write_text(
            '<TEI xmlns="http://www.tei-c.org/ns/1.0"/>', encoding="utf-8"
        )

    metsn = METS[1:-1]
    catalogue = results / "korrespondenzen"
    for object_id, local_scans in (("o_szd.1", (1, 3)), ("o_szd.2", (1, 2))):
        obj = backup / "korrespondenzen" / object_id
        (obj / "images").mkdir(parents=True)
        (obj / "mets.xml").write_text(
            f'<mets xmlns="{metsn}"><structMap TYPE="PHYSICAL"><div>'
            '<fptr FILEID="IMG.1"/><fptr FILEID="IMG.2"/>'
            "</div></structMap></mets>",
            encoding="utf-8",
        )
        for number in local_scans:
            (obj / "images" / f"IMG_{number}.jpg").write_bytes(b"sample-image")
        raw = {
            "object_id": object_id,
            "collection": "korrespondenzen",
            "model": "test-model",
            "metadata": {
                "images": [f"https://example.org/IMG.{n}" for n in local_scans]
            },
            "result": {
                "pages": [
                    {"page": n, "type": "content", "transcription": "example"}
                    for n in local_scans
                ]
            },
            "quality_signals": {"needs_review": False},
        }
        (catalogue / f"{object_id}_test-model.json").write_text(
            json.dumps(raw), encoding="utf-8"
        )

    first = audit(backup, results, catalogues, "test-model", None, 2)
    assert first == audit(backup, results, catalogues, "test-model", None, 2)
    assert first["errors"] == []
    assert first["summary"]["scans_by_source_basis"] == {"mets": 4}
    missing, extra = first["objects"][0]["scans"][1:3]
    assert {"source_image_missing", "htr_page_missing"} <= set(missing["flags"])
    assert not extra["expected"]
    assert "scan_outside_expected_sequence" in extra["flags"]
    assert first["unflagged_eligible_by_stratum"] == {"korrespondenzen/content": 2}
    assert {row["object_id"] for row in first["unflagged_sample"]} == {"o_szd.2"}
    assert all(row["sha256"] for row in first["unflagged_sample"])
