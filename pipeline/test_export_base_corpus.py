"""Check the scan and reading boundaries of the offline base export."""

from hashlib import sha256
from pathlib import Path

import pytest
from export_base_corpus import TEI, apply_reading, project, render
from lxml import etree


def test_repeated_id_placeholder_and_blank_are_distinct(tmp_path: Path) -> None:
    row = {
        "object_id": "o_szd.351",
        "collection": "werke",
        "source_basis": "mets",
        "expected_scan_sequence": [121, 122, 123, 124],
        "htr_recorded_review_status": None,
        "scans": [
            {"scan": n, "image": None, "flags": ["htr_placeholder"] if n == 122 else []}
            for n in range(121, 125)
        ],
    }
    data = {
        "result": {
            "pages": [
                {"page": 121, "transcription": "A"},
                {"page": 121, "transcription": "B"},
                {"page": 122, "transcription": ""},
                {"page": 123, "type": "blank", "transcription": ""},
            ]
        }
    }
    pj, audit = project(row, data, tmp_path)
    root = etree.fromstring(render(pj, audit))
    assert [pb.get("n") for pb in root.iter(TEI + "pb")] == ["121", "122", "123", "124"]
    assert audit["empty"] == [123]
    assert audit["gaps"] == {
        121: "uncertainAlignment",
        122: "untranscribed",
        124: "untranscribed",
    }
    assert len(list(root.iter(TEI + "gap"))) == 3


def test_reading_is_bound_to_source_image_and_unique_span(tmp_path: Path) -> None:
    image = tmp_path / "IMG_1.jpg"
    image.write_bytes(b"fixture")
    before = "muß für ihn bloß angefühlt"
    pj = {"pages": [{"page": 1, "text": before}], "source": {"images": [image.name]}}
    audit = {"source_sha256": "source"}
    edit = {
        "source_sha256": "source",
        "image_sha256": sha256(image.read_bytes()).hexdigest(),
        "scan": 1,
        "before": before,
        "after": "muß für ihn nicht bloß angefühlt",
    }
    with pytest.raises(ValueError, match="another transcription"):
        apply_reading(pj, audit, dict(edit, source_sha256="changed"), tmp_path)
    with pytest.raises(ValueError, match="Image changed"):
        apply_reading(pj, audit, dict(edit, image_sha256="changed"), tmp_path)
    apply_reading(pj, audit, edit, tmp_path)
    assert pj["pages"][0]["text"] == edit["after"]
    assert audit["agent_readings"] == [edit]
    with pytest.raises(ValueError, match="anchor"):
        apply_reading(pj, audit, edit, tmp_path)
