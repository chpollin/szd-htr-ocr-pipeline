"""Check the frozen reference contract with a synthetic stratum and image binding."""

import hashlib
import json
from pathlib import Path

import pytest
from freeze_confirmed_reference import _write_snapshot, freeze


def _fixture(tmp_path: Path) -> tuple[Path, Path, Path, Path]:
    """Two short scans expose the separate archived and inferred baseline paths."""
    results = tmp_path / "results"
    backup = tmp_path / "backup"
    object_id = "o_szd.3202"
    collection = "autographen"
    image = backup / collection / object_id / "images" / "IMG_1.jpg"
    image.parent.mkdir(parents=True)
    image.write_bytes(b"source image payload")
    result = results / collection / f"{object_id}_model.json"
    result.parent.mkdir(parents=True)
    result.write_text(
        json.dumps(
            {
                "object_id": object_id,
                "collection": collection,
                "model": "model",
                "review": {"status": "gt_verified"},
                "result": {
                    "pages": [
                        {
                            "page": 1,
                            "transcription": "Salz-\nburg",
                            "transcription_llm": "SalzbUrg",
                        },
                        {"page": 2, "transcription": "Wien"},
                    ]
                },
            }
        ),
        encoding="utf-8",
    )
    inventory = tmp_path / "inventory.json"
    inventory.write_text(
        json.dumps(
            {
                "format": "szd-scan-inventory-v1",
                "input_sha256": {
                    str(result): hashlib.sha256(result.read_bytes()).hexdigest()
                },
                "objects": [
                    {
                        "object_id": object_id,
                        "collection": collection,
                        "htr_recorded_model": "model",
                        "htr_recorded_review_status": "gt_verified",
                        "flags": [],
                        "htr_scan_ids": [1, 2],
                        "scans": [
                            {
                                "scan": 1,
                                "expected": True,
                                "source_basis": "mets",
                                "image": str(image),
                                "flags": [],
                            },
                            {
                                "scan": 2,
                                "expected": True,
                                "source_basis": "mets",
                                "image": None,
                                "flags": ["source_image_missing"],
                            },
                        ],
                    },
                    {
                        "htr_recorded_review_status": "agent_verified",
                        "object_id": "o_szd.155",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    return inventory, results, backup, result


def test_freeze_keeps_review_and_baseline_provenance(tmp_path: Path) -> None:
    inventory, results, backup, result = _fixture(tmp_path)
    before = result.read_bytes()
    snapshot = freeze(inventory, results, backup, include_text=True)
    assert snapshot["summary"]["objects"] == 1
    assert snapshot["summary"]["aligned_text_pages"] == 1
    assert snapshot["summary"]["text_pages"] == 2
    obj = snapshot["objects"][0]
    first, second = obj["pages"]
    assert obj["review_status"] == "gt_verified"
    assert first["reference_normalized"] == "Salzburg"
    assert first["baseline_origin"] == "archived_transcription_llm"
    assert first["image_binding"] == "aligned"
    assert second["baseline_origin"] == "assumed_unchanged_after_approval"
    assert second["image_binding"] == "missing"
    assert result.read_bytes() == before
    assert (
        "reference_text"
        not in freeze(inventory, results, backup)["objects"][0]["pages"][0]
    )
    out = tmp_path / "reference.json"
    assert _write_snapshot(out, snapshot) == "written"
    assert _write_snapshot(out, snapshot) == "unchanged"
    with pytest.raises(ValueError, match="different bytes"):
        _write_snapshot(out, {"unexpected": "overwrite"})
    assert json.loads(out.read_text(encoding="utf-8")) == snapshot


def test_freeze_refuses_result_bytes_after_inventory(tmp_path: Path) -> None:
    inventory, results, backup, result = _fixture(tmp_path)
    result.write_bytes(result.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="Inventory hash disagrees"):
        freeze(inventory, results, backup)


def test_freeze_leaves_out_approvals_without_a_recorded_reviewer(tmp_path: Path) -> None:
    inventory, results, backup, _ = _fixture(tmp_path)
    data = json.loads(inventory.read_text(encoding="utf-8"))
    data["objects"][0]["htr_reviewer_recorded"] = False
    inventory.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="no approved or gt_verified"):
        freeze(inventory, results, backup)
