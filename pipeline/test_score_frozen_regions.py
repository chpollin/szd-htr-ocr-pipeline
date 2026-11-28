"""Regression checks for image-bound, archived-baseline region scoring."""

import json
from hashlib import sha256
from pathlib import Path

import evaluate
import pytest
from score_frozen_regions import score


def _write(path: Path, value: dict) -> str:
    data = json.dumps(value).encode()
    path.write_bytes(data)
    return sha256(data).hexdigest()


def _inputs(tmp_path: Path) -> tuple[Path, Path, Path, dict]:
    reference = tmp_path / "reference.json"
    candidates = tmp_path / "candidates.json"
    regions = tmp_path / "regions.json"
    image = tmp_path / "IMG.1.jpg"
    image.write_bytes(b"frozen image bytes")
    image_hash = sha256(image.read_bytes()).hexdigest()
    page = {
        "scan": 1,
        "baseline_origin": "archived_transcription_llm",
        "image_binding": "aligned",
        "image_sha256": image_hash,
        "local_image": str(image),
        "reference_text": "tief\nhier",
        "baseline_text": "hief",
    }
    ref_hash = _write(
        reference,
        {
            "format": "szd-confirmed-reference-v1",
            "text_fields_included": True,
            "normalization_sha256": sha256(
                Path(evaluate.__file__).read_bytes()
            ).hexdigest(),
            "objects": [
                {
                    "object_id": "o_szd.1222",
                    "review_status": "approved",
                    "pages": [
                        page,
                        {
                            **page,
                            "scan": 2,
                            "baseline_origin": "assumed_unchanged_after_approval",
                        },
                    ],
                },
            ],
        },
    )
    cand_hash = _write(
        candidates,
        {
            "format": "szd-region-candidates-v1",
            "readings": [
                {
                    "object_id": "o_szd.1222",
                    "scan": 1,
                    "image_sha256": image_hash,
                    "text": "tief hieb",
                }
            ],
        },
    )
    row = {
        "object_id": "o_szd.1222",
        "scan": 1,
        "region_id": "body",
        "image_sha256": image_hash,
    }
    selection = {
        "format": "szd-region-alignment-v1",
        "reference_sha256": ref_hash,
        "candidate_sha256": cand_hash,
        "region_selection": "post_reading_exploratory",
        "regions": [
            {
                **row,
                "spans": {"reference": [0, 4], "baseline": [0, 4], "candidate": [0, 4]},
            },
            {
                **row,
                "region_id": "hello",
                "spans": {"reference": [5, 9], "baseline": None, "candidate": [5, 9]},
            },
            {**row, "region_id": "unknown", "exclude": "unresolved_alignment"},
            {**row, "scan": 2},
        ],
    }
    _write(regions, selection)
    return reference, candidates, regions, selection


def test_scored_regions_share_reference_denominator_and_explain_exclusions(
    tmp_path: Path,
) -> None:
    reference, candidates, regions, _ = _inputs(tmp_path)
    report = score(reference, candidates, regions)
    assert report["reference_kind"] == "human_collated_model_transcription"
    assert report["historical_image_identity_verified"] is False
    assert report["summary"] == {
        "requested_regions": 4,
        "requested_scans": 2,
        "scored_regions": 2,
        "scored_scans": 1,
        "excluded_regions": 2,
        "invalid_regions": 0,
        "reasons": {"unresolved_alignment": 1, "no_archived_baseline": 1},
        "outcomes": {"improved": 2},
        "reference_characters": 8,
        "baseline_character_edits": 5,
        "candidate_character_edits": 1,
        "baseline_cer": 5 / 8,
        "candidate_cer": 1 / 8,
    }
    assert "hief" not in json.dumps(report)
    assert report == score(reference, candidates, regions)


def test_rejects_reused_offsets_and_changed_image(tmp_path: Path) -> None:
    reference, candidates, regions, selection = _inputs(tmp_path)
    a = selection["regions"][0]
    selection["regions"].append({**a, "region_id": "overlap"})
    _write(regions, selection)
    report = score(reference, candidates, regions)
    assert report["summary"]["reasons"]["overlapping_region_span"] == 1
    assert report["summary"]["scored_regions"] == 2

    (tmp_path / "IMG.1.jpg").write_bytes(b"changed scan")
    report = score(reference, candidates, regions)
    assert report["summary"]["reasons"]["local_image_changed_since_freeze"] == 3
    assert report["summary"]["baseline_cer"] is None
    assert report["summary"]["candidate_cer"] is None


def test_conflicting_candidate_hash_and_changed_candidate_bytes(tmp_path: Path) -> None:
    reference, candidates, regions, selection = _inputs(tmp_path)
    candidate = json.loads(candidates.read_bytes())
    candidate["readings"][0]["image_sha256"] = "other image"
    digest = _write(candidates, candidate)
    with pytest.raises(ValueError, match="differ from the region manifest"):
        score(reference, candidates, regions)
    selection["candidate_sha256"] = digest
    _write(regions, selection)
    report = score(reference, candidates, regions)
    assert report["summary"]["reasons"]["conflicting_image_hash"] == 2
    assert report["summary"]["scored_regions"] == 0
