"""CER from edits must never count agent corrections as human corrections."""

import json
from pathlib import Path

from report_cer_from_edits import collect, edit_source, render, summarize


def _write(
    path: Path, object_id: str, status: str, source: str, raw: str, corrected: str
) -> None:
    path.write_text(
        json.dumps(
            {
                "object_id": object_id,
                "review": {"status": status},
                "result": {
                    "pages": [
                        {
                            "page": 1,
                            "transcription_llm": raw,
                            "transcription": corrected,
                            "edit_history": [
                                {"original_transcription": raw, "source": source}
                            ],
                        }
                    ]
                },
            }
        ),
        encoding="utf-8",
    )


def test_agent_edits_are_not_counted_as_human(tmp_path: Path) -> None:
    coll = tmp_path / "werke"
    coll.mkdir()
    # human page: 1 of 10 characters wrong; agent page: identical text
    _write(coll / "o_h.json", "o_h", "approved", "human", "abcdefghiX", "abcdefghij")
    _write(
        coll / "o_a.json", "o_a", "agent_verified", "agent", "0123456789", "0123456789"
    )

    rows, _ = collect(tmp_path, None)
    summary = summarize(rows)

    assert summary["human"]["pages"] == 1
    assert summary["human"]["cer"] == 0.1
    assert summary["agent"]["pages"] == 1
    assert summary["agent"]["cer"] == 0.0


def test_mixed_and_missing_sources_stay_out_of_human() -> None:
    assert (
        edit_source({"edit_history": [{"source": "human"}, {"source": "agent"}]})
        == "mixed"
    )
    assert edit_source({"edit_history": [{}]}) == "unknown"
    assert edit_source({}) == "unknown"
    for source in ("human", "agent"):
        for extra in ({}, {"source": "other"}):
            assert (
                edit_source({"edit_history": [{"source": source}, extra]}) == "unknown"
            )


def test_normalized_counts_include_insertions_on_empty_references(
    tmp_path: Path,
) -> None:
    collection = tmp_path / "werke"
    collection.mkdir()
    _write(collection / "a.json", "a", "approved", "human", "abc", "[?]")
    _write(collection / "b.json", "b", "approved", "human", "ab", "{ab}  ")
    _write(collection / "c.json", "c", "agent_verified", "agent", "xy", "")

    rows, approved_clean = collect(tmp_path, None)
    summary = summarize(rows)
    assert summary["human"]["chars"] == 2
    assert summary["human"]["distance"] == 3
    assert summary["human"]["cer"] == 1.5
    assert summary["agent"]["distance"] == 2
    assert summary["agent"]["cer"] is None
    assert "| a | werke | 1 | human | approved | undefiniert | 0 | 3 |" in render(
        rows, approved_clean
    )


def test_unrecorded_approvals_contribute_neither_edits_nor_clean_objects(
    tmp_path: Path,
) -> None:
    collection = tmp_path / "korrespondenzen"
    collection.mkdir()
    review = {"status": "approved", "reviewer_recorded": False}
    for edited in (True, False):
        path = collection / f"{edited}.json"
        _write(path, path.stem, "approved", "human", "abc", "ab")
        data = json.loads(path.read_text(encoding="utf-8"))
        data["review"] = review
        if not edited:
            data["result"]["pages"] = [{"page": 1, "transcription": "ab"}]
        path.write_text(json.dumps(data), encoding="utf-8")

    assert collect(tmp_path, None) == ([], 0)


def test_query_does_not_turn_an_edit_into_a_clean_approval(tmp_path: Path) -> None:
    collection = tmp_path / "werke"
    collection.mkdir()
    path = collection / "a.json"
    _write(path, "a", "approved", "human", "abc", "ab")
    data = json.loads(path.read_text(encoding="utf-8"))
    data["result"]["pages"].append({"page": 2, "transcription": "ab"})
    data["consult"] = [{"page_position": 1}]
    path.write_text(json.dumps(data), encoding="utf-8")
    assert collect(tmp_path, None) == ([], 0)
