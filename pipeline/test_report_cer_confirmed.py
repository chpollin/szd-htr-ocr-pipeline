"""Checks that the confirmed-text error rate counts what its docstring says."""

from evaluate import levenshtein
from report_cer_confirmed import measure_object, with_rates


def _object(status: str, pages: list[dict]) -> dict:
    return {"review": {"status": status}, "result": {"pages": pages}}


def test_levenshtein_known_answers() -> None:
    assert levenshtein("kitten", "sitting") == 3
    assert levenshtein("", "abc") == 3
    assert levenshtein("auch tief", "auch tief") == 0


def test_only_human_statuses_are_measured() -> None:
    page = {"transcription": "nicht tief", "transcription_llm": "auch tief"}
    assert measure_object(_object("agent_verified", [page])) is None
    assert measure_object(_object("approved", [page])) is not None


def test_edited_page_counts_its_distance_and_unedited_page_counts_zero() -> None:
    counts = measure_object(
        _object(
            "approved",
            [
                {"transcription": "nicht tief", "transcription_llm": "auch tief"},
                {"transcription": "Salzburg"},
                {"transcription": ""},
            ],
        )
    )
    assert counts == {
        "pages": 3,
        "pages_with_text": 2,
        "pages_edited": 1,
        "distance": levenshtein("auch tief", "nicht tief"),
        "chars": len("nicht tief") + len("Salzburg"),
    }


def test_rate_is_distance_over_confirmed_characters() -> None:
    rows = with_rates(
        {
            "korrespondenzen": {
                "objects": 1,
                "pages": 1,
                "pages_with_text": 1,
                "pages_edited": 1,
                "distance": 5,
                "chars": 100,
            }
        }
    )
    assert rows["all"]["cer"] == 0.05


def test_empty_confirmed_reference_counts_insertions() -> None:
    counts = measure_object(
        _object("gt_verified", [{"transcription": "[?]", "transcription_llm": "{abc}"}])
    )
    assert counts == {
        "pages": 1,
        "pages_with_text": 0,
        "pages_edited": 1,
        "distance": 3,
        "chars": 0,
    }
    rows = with_rates({"werke": {"objects": 1, **counts}})
    assert rows["all"]["distance"] == 3
    assert rows["all"]["cer"] is None


def test_a_page_with_an_open_query_counts_only_after_the_answer() -> None:
    pages = [{"transcription": "Salzburg"}, {"transcription": "Wien", "transcription_llm": "Wein"}]
    waiting = {**_object("approved", pages), "consult": [{"page_position": 2, "note": "Name?"}]}
    assert measure_object(waiting)["pages"] == 1
    assert measure_object(waiting)["distance"] == 0
    waiting["consult"][0]["resolved_at"] = "2026-12-25T12:00:00"
    assert measure_object(waiting)["pages"] == 2
    assert measure_object(waiting)["distance"] == 2
