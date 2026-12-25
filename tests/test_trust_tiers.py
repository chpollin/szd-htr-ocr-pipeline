"""Trust-tier transitions in the review API (pipeline/serve.py).

Four tiers are stored, not derived: gt_verified, approved, agent_verified, and
the absent review block. These tests pin the three properties the project makes
claims about: only known statuses are written, the machine-generated text
survives a human correction in transcription_llm plus edit_history, and the
review status stays separate from model confidence and quality signals.
"""

import json

import pytest

import reviewer
import serve
from result_files import find_result_file, mark_merged_correction, read_json, revision

COLLECTION = "lebensdokumente"
OBJECT_ID = "o_szd.9001"
MODEL = "gemini-3.1-flash-lite-preview"

BASE_RESULT = {
    "object_id": OBJECT_ID,
    "collection": COLLECTION,
    "group": "A",
    "model": MODEL,
    "result": {
        "pages": [
            {"page": 1, "transcription": "maschinelle Fassung", "notes": "", "type": "content"},
            {"page": 2, "transcription": "zweite Seite", "notes": "", "type": "content"},
        ],
        "confidence": "high",
        "confidence_notes": "",
    },
    "quality_signals": {"needs_review": True, "needs_review_reasons": ["short_page"]},
}


@pytest.fixture
def result_file(tmp_path, monkeypatch):
    """An isolated results tree with one object, wired into serve.py."""
    monkeypatch.setattr(serve, "RESULTS_BASE", tmp_path)
    col_dir = tmp_path / COLLECTION
    col_dir.mkdir()
    path = col_dir / f"{OBJECT_ID}_{MODEL}.json"
    path.write_text(json.dumps(BASE_RESULT, ensure_ascii=False), encoding="utf-8")
    return path


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _current(request: dict) -> dict:
    """The request with the revision of the stored state, as the viewer sends it."""
    path = find_result_file(serve.RESULTS_BASE / request["collection"], request["object_id"])
    return {"expected_revision": revision(read_json(path)), **request}


def edit(request: dict) -> dict:
    return serve.handle_edit(_current(request))


def approve(request: dict) -> dict:
    return serve.handle_approve(_current(request))


@pytest.mark.parametrize("status", ["gt_verified", "approved", "agent_verified"])
def test_approve_writes_each_known_tier(result_file, status):
    out = approve({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "status": status, "reviewed_by": "test-reviewer", "agent_model": "some-model",
    })
    assert out.get("ok"), out
    assert load(result_file)["review"]["status"] == status


def test_approve_rejects_unknown_tier(result_file):
    out = approve({
        "object_id": OBJECT_ID, "collection": COLLECTION, "status": "verified",
    })
    assert "error" in out
    assert "review" not in load(result_file)


def test_agent_tier_records_the_verifying_model(result_file):
    approve({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "status": "agent_verified", "agent_model": "claude-opus-4-6",
        "errors_found": 2, "reviewed_by": "test-agent",
    })
    review = load(result_file)["review"]
    assert review["agent_model"] == "claude-opus-4-6"
    assert review["errors_found"] == 2


def test_edit_preserves_the_machine_state_and_logs_provenance(result_file):
    edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [{"page": 1, "transcription": "korrigierte Fassung"}],
        "reviewed_by": "test-reviewer",
    })
    page = load(result_file)["result"]["pages"][0]

    assert page["transcription"] == "korrigierte Fassung"
    assert page["transcription_llm"] == "maschinelle Fassung"
    assert len(page["edit_history"]) == 1
    entry = page["edit_history"][0]
    assert entry["original_transcription"] == "maschinelle Fassung"
    assert entry["source"] == "human"
    assert entry["edited_by"] == "test-reviewer"


def test_second_edit_appends_history_without_overwriting_the_machine_state(result_file):
    for text in ("erste Korrektur", "zweite Korrektur"):
        edit({
            "object_id": OBJECT_ID, "collection": COLLECTION,
            "pages": [{"page": 1, "transcription": text}],
            "reviewed_by": "test-reviewer",
        })
    page = load(result_file)["result"]["pages"][0]

    assert page["transcription_llm"] == "maschinelle Fassung"
    assert [e["original_transcription"] for e in page["edit_history"]] == [
        "maschinelle Fassung", "erste Korrektur",
    ]


def test_unchanged_page_creates_no_history(result_file):
    edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [{"page": 1, "transcription": "maschinelle Fassung"}],
    })
    page = load(result_file)["result"]["pages"][0]
    assert "edit_history" not in page
    assert "transcription_llm" not in page


@pytest.mark.parametrize("status", ["agent_verified", "approved", "gt_verified"])
def test_edit_path_cannot_claim_a_tier(result_file, status):
    before = result_file.read_bytes()
    out = edit({
        "object_id": OBJECT_ID, "collection": COLLECTION, "status": status,
        "pages": [{"page": 1, "transcription": "korrigierte Fassung"}],
    })
    assert out["status_code"] == 400
    assert result_file.read_bytes() == before


REQUEST = {"object_id": OBJECT_ID, "collection": COLLECTION, "reviewed_by": "test-reviewer"}
FIRST_PAGE = {"pages": [{"page": 1, "transcription": "korrigierte Fassung"}]}


def test_correction_of_an_unchecked_object_leaves_it_unchecked(result_file):
    assert edit({**REQUEST, **FIRST_PAGE})["review"] is None
    assert "review" not in load(result_file)


def test_correction_of_an_agent_checked_object_keeps_the_agent_status(result_file):
    approve({**REQUEST, "status": "agent_verified", "agent_model": "some-model"})
    edit({**REQUEST, **FIRST_PAGE})
    review = load(result_file)["review"]
    assert review["status"] == "agent_verified"
    assert review["corrected_at"]


def test_correction_after_an_approval_keeps_name_and_time_and_is_marked(result_file):
    approve({**REQUEST, "status": "approved"})
    before = load(result_file)["review"]
    edit({**REQUEST, **FIRST_PAGE, "reviewed_by": "someone-else"})
    review = load(result_file)["review"]
    assert {k: review[k] for k in ("status", "reviewed_by", "reviewed_at")} == {
        k: before[k] for k in ("status", "reviewed_by", "reviewed_at")
    }
    assert review["corrected_at"] > before["reviewed_at"]
    approve({**REQUEST, "status": "approved"})
    assert "corrected_at" not in load(result_file)["review"]


def test_ground_truth_lapses_with_a_correction_until_it_is_confirmed_again(result_file):
    approve({**REQUEST, "status": "gt_verified"})
    edit({**REQUEST, "pages": [{"page": 1, "transcription": "maschinelle Fassung"}]})
    assert load(result_file)["review"]["status"] == "gt_verified", "an unchanged text changes nothing"
    edit({**REQUEST, **FIRST_PAGE})
    review = load(result_file)["review"]
    assert (review["status"], review["previous_status"]) == ("approved", "gt_verified")
    approve({**REQUEST, "status": "gt_verified"})
    assert not {"previous_status", "corrected_at"} & set(load(result_file)["review"])


def test_agent_never_replaces_a_human_approval(result_file):
    approve({**REQUEST, "status": "gt_verified"})
    before = result_file.read_bytes()
    out = approve({**REQUEST, "status": "agent_verified", "agent_model": "some-model"})
    assert out["status_code"] == 409
    assert result_file.read_bytes() == before


def test_withdrawal_restores_the_state_before_the_approval(result_file):
    assert approve({**REQUEST, "status": "withdrawn"})["status_code"] == 400
    approve({**REQUEST, "status": "approved"})
    approve({**REQUEST, "status": "withdrawn"})
    assert "review" not in load(result_file)
    approve({**REQUEST, "status": "agent_verified", "agent_model": "some-model"})
    agent = load(result_file)["review"]
    approve({**REQUEST, "status": "approved"})
    approve({**REQUEST, "status": "gt_verified"})
    approve({**REQUEST, "status": "withdrawn"})
    assert load(result_file)["review"] == agent


def test_withdrawal_names_corrections_the_agent_check_does_not_cover(result_file):
    approve({**REQUEST, "status": "agent_verified", "agent_model": "some-model"})
    approve({**REQUEST, "status": "approved"})
    edit({**REQUEST, **FIRST_PAGE})
    approve({**REQUEST, "status": "withdrawn"})
    review = load(result_file)["review"]
    assert (review["status"], review["edited_pages"]) == ("agent_verified", [1])
    assert review["corrected_at"] > review["reviewed_at"]


@pytest.mark.parametrize("status, after", [("approved", "approved"), ("gt_verified", "approved")])
def test_check_and_correction_joined_by_git_are_not_taken_for_a_checked_text(result_file, status, after):
    """Two computers start from the same unchecked object; git finds no conflict."""
    start = result_file.read_bytes()
    edit({**REQUEST, **FIRST_PAGE})
    corrected = load(result_file)
    result_file.write_bytes(start)
    approve({**REQUEST, "status": status})
    checked = load(result_file)
    assert not mark_merged_correction(checked)
    merged = {**corrected, "review": dict(checked["review"])}
    assert mark_merged_correction(merged)
    review = merged["review"]
    assert (review["status"], review["edited_pages"]) == (after, [1])
    assert review["corrected_at"] and review["reviewed_at"] == checked["review"]["reviewed_at"]
    assert not mark_merged_correction(merged)


def test_ground_truth_beside_the_mark_of_a_correction_lapses(result_file):
    """Agent check and approval came first, so git takes the status from one side and the mark from the other."""
    approve({**REQUEST, "status": "agent_verified", "agent_model": "m"})
    approve({**REQUEST, "status": "approved"})
    start = result_file.read_bytes()
    edit({**REQUEST, **FIRST_PAGE})
    corrected = load(result_file)
    result_file.write_bytes(start)
    approve({**REQUEST, "status": "gt_verified"})
    merged = {**corrected, "review": {**corrected["review"], **load(result_file)["review"]}}
    assert mark_merged_correction(merged)
    assert (merged["review"]["status"], merged["review"]["previous_status"]) == ("approved", "gt_verified")
    assert not mark_merged_correction(merged)


def test_suggested_name_keeps_its_umlauts(monkeypatch, tmp_path):
    """git writes UTF-8, Windows would read it as cp1252."""
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "user.name")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "Jörg Müller")
    assert reviewer._git_user_name() == "Jörg Müller"


def test_query_sent_again_is_stored_once(result_file):
    ask = {**REQUEST, "page_position": 2, "note": "Name?"}
    assert serve.handle_consult(ask)["ok"] and serve.handle_consult(ask)["ok"]
    assert len(load(result_file)["consult"]) == 1


@pytest.mark.parametrize("extra", [
    {},
    {"pages": []},
    {"pages": {}},
    {"pages": [{"page": 1, "text": "Tippfehler im Feldnamen"}]},
    {"pages": [{"page": 1, "transcription": 5}]},
    {"pages": [{"page": 1, "transcription": None}]},
    {"pages": [{"page": 99, "transcription": "gibt es nicht"}]},
    {"pages": [{"page": 1, "transcription": "gut"}, {"page": 99, "transcription": "schlecht"}]},
    {"pages": [{"page": 1, "transcription": "gut", "notes": "wird nicht gespeichert"}]},
])
def test_invalid_edit_changes_nothing_and_says_so(result_file, extra):
    before = result_file.read_bytes()
    assert edit({**REQUEST, **extra})["status_code"] == 400
    assert result_file.read_bytes() == before


@pytest.mark.parametrize("extra", [
    {},
    {"status": "agent_verified"},
    {"status": "agent_verified", "agent_model": "m", "estimated_accuracy": float("nan")},
    {"status": "agent_verified", "agent_model": "m", "errors_found": "2"},
    {"status": "agent_verified", "agent_model": "m", **FIRST_PAGE},
    {"status": "approved", "pages": ""},
    {"status": "approved", "pages": {}},
    {"status": "approved", "reviewed_by": ""},
    {"status": "approved", "reviewed_by": "  "},
    {"status": "approved", "reviewed_by": 5},
])
def test_invalid_approval_changes_nothing_and_says_so(result_file, extra):
    before = result_file.read_bytes()
    assert approve({**REQUEST, **extra})["status_code"] == 400
    assert result_file.read_bytes() == before


@pytest.mark.parametrize("handler, extra", [
    (serve.handle_edit, FIRST_PAGE), (serve.handle_approve, {"status": "approved"}),
])
def test_change_of_a_script_is_noticed(result_file, handler, extra):
    """A rerun or a script leaves reviewed_at as it is, for most objects None."""
    seen = revision(load(result_file))
    data = load(result_file)
    data["result"]["pages"][1]["transcription"] = "vom Skript"
    result_file.write_text(json.dumps(data), encoding="utf-8")
    assert handler({**REQUEST, **extra, "expected_revision": seen})["status_code"] == 409
    assert handler({**REQUEST, **extra})["status_code"] == 428
    assert load(result_file) == data


def test_query_stands_beside_the_status_and_keeps_its_answer(result_file):
    ask = {**REQUEST, "page_position": 2, "note": "  Name in Zeile 3? "}
    [query] = serve.handle_consult(ask)["consult"]
    assert query["note"] == "Name in Zeile 3?"
    approve({**REQUEST, "status": "approved"})
    settle = {**REQUEST, "resolve": query["requested_at"]}
    assert serve.handle_consult(settle)["status_code"] == 400, "without an answer"
    assert serve.handle_consult({**settle, "answer": "Lotte"})["ok"]
    assert serve.handle_consult({**settle, "answer": "anders"})["status_code"] == 409
    data = load(result_file)
    assert data["review"]["status"] == "approved"
    assert (data["consult"][0]["answer"], data["consult"][0]["page_position"]) == ("Lotte", 2)
    for wrong in ({"page_position": 3}, {"note": " "}, {"resolve": "gibt es nicht"}):
        assert "error" in serve.handle_consult({**ask, **wrong})


def test_tier_stays_separate_from_confidence_and_signals(result_file):
    """No aggregation: approving an object leaves the other judgements untouched."""
    approve({
        "object_id": OBJECT_ID, "collection": COLLECTION, "status": "approved",
    })
    data = load(result_file)

    assert data["result"]["confidence"] == "high"
    assert data["quality_signals"]["needs_review"] is True
    assert not {"trust_score", "confidence_score", "score"} & set(data)


# --- Befund 1: Reject approving or editing objects with empty result.pages ---


def test_approve_rejects_object_with_empty_pages(tmp_path, monkeypatch):
    """An object with empty result.pages cannot be approved or gt_verified."""
    monkeypatch.setattr(serve, "RESULTS_BASE", tmp_path)
    col_dir = tmp_path / COLLECTION
    col_dir.mkdir()
    empty_obj = {
        "object_id": OBJECT_ID,
        "collection": COLLECTION,
        "group": "A",
        "model": MODEL,
        "result": {"raw": "broken output"},
    }
    path = col_dir / f"{OBJECT_ID}_{MODEL}.json"
    path.write_text(json.dumps(empty_obj, ensure_ascii=False), encoding="utf-8")

    for status in ("approved", "gt_verified", "agent_verified"):
        out = approve({
            "object_id": OBJECT_ID, "collection": COLLECTION, "status": status,
        })
        assert "error" in out
        assert "review" not in load(path)


def test_edit_rejects_object_with_empty_pages(tmp_path, monkeypatch):
    """An object with empty result.pages cannot be edited."""
    monkeypatch.setattr(serve, "RESULTS_BASE", tmp_path)
    col_dir = tmp_path / COLLECTION
    col_dir.mkdir()
    empty_obj = {
        "object_id": OBJECT_ID,
        "collection": COLLECTION,
        "group": "A",
        "model": MODEL,
        "result": {"pages": []},
    }
    path = col_dir / f"{OBJECT_ID}_{MODEL}.json"
    path.write_text(json.dumps(empty_obj, ensure_ascii=False), encoding="utf-8")

    out = edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [{"page": 1, "page_position": 1, "transcription": "neu"}],
    })
    assert "error" in out
    assert "review" not in load(path)


# --- Viewer page addressing: page_position (duplicate pages + color_chart shift) ---


def test_edit_by_page_position_disambiguates_duplicate_page_numbers(tmp_path, monkeypatch):
    """Duplicate page numbers (like o_szd.351 p. 121) must edit the exact position."""
    monkeypatch.setattr(serve, "RESULTS_BASE", tmp_path)
    col_dir = tmp_path / COLLECTION
    col_dir.mkdir()
    dup_obj = {
        "object_id": OBJECT_ID,
        "collection": COLLECTION,
        "group": "A",
        "model": MODEL,
        "result": {
            "pages": [
                {"page": 120, "transcription": "Seite 120", "notes": "", "type": "content"},
                {"page": 121, "transcription": "Erste 121", "notes": "", "type": "content"},
                {"page": 121, "transcription": "Zweite 121", "notes": "", "type": "content"},
            ],
        },
    }
    path = col_dir / f"{OBJECT_ID}_{MODEL}.json"
    path.write_text(json.dumps(dup_obj, ensure_ascii=False), encoding="utf-8")

    # Editing first 121 via page_position=2 leaves second 121 untouched
    out = edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [{"page": 121, "page_position": 2, "transcription": "Erste 121 korrigiert"}],
        "reviewed_by": "test-reviewer",
    })
    assert out.get("ok"), out
    pages = load(path)["result"]["pages"]
    assert pages[1]["transcription"] == "Erste 121 korrigiert"
    assert pages[1]["transcription_llm"] == "Erste 121"
    assert pages[2]["transcription"] == "Zweite 121"
    assert "transcription_llm" not in pages[2]


def test_edit_ambiguous_page_without_page_position_returns_error(tmp_path, monkeypatch):
    """Without page_position, editing a duplicate page number must fail (400/409)."""
    monkeypatch.setattr(serve, "RESULTS_BASE", tmp_path)
    col_dir = tmp_path / COLLECTION
    col_dir.mkdir()
    dup_obj = {
        "object_id": OBJECT_ID,
        "collection": COLLECTION,
        "group": "A",
        "model": MODEL,
        "result": {
            "pages": [
                {"page": 121, "transcription": "Erste 121", "notes": "", "type": "content"},
                {"page": 121, "transcription": "Zweite 121", "notes": "", "type": "content"},
            ],
        },
    }
    path = col_dir / f"{OBJECT_ID}_{MODEL}.json"
    path.write_text(json.dumps(dup_obj, ensure_ascii=False), encoding="utf-8")

    out = edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [{"page": 121, "transcription": "unklar"}],
    })
    assert "error" in out
    assert out.get("status_code") in (400, 409)
    pages = load(path)["result"]["pages"]
    assert pages[0]["transcription"] == "Erste 121"
    assert pages[1]["transcription"] == "Zweite 121"


def test_edit_by_page_position_handles_leading_and_intermediate_color_charts(tmp_path, monkeypatch):
    """Objects with leading/intermediate color_chart pages address the exact result.pages slot."""
    monkeypatch.setattr(serve, "RESULTS_BASE", tmp_path)
    col_dir = tmp_path / COLLECTION
    col_dir.mkdir()
    chart_obj = {
        "object_id": OBJECT_ID,
        "collection": COLLECTION,
        "group": "A",
        "model": MODEL,
        "result": {
            "pages": [
                {"page": 1, "transcription": "", "notes": "Farbkarte", "type": "color_chart"},
                {"page": 2, "transcription": "Text eins", "notes": "", "type": "content"},
                {"page": 3, "transcription": "", "notes": "Farbkarte 2", "type": "color_chart"},
                {"page": 4, "transcription": "Text zwei", "notes": "", "type": "content"},
            ],
        },
    }
    path = col_dir / f"{OBJECT_ID}_{MODEL}.json"
    path.write_text(json.dumps(chart_obj, ensure_ascii=False), encoding="utf-8")

    # Viewer filters out color_chart: index 0 -> page_position=2, index 1 -> page_position=4
    out = edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [
            {"page": 2, "page_position": 2, "transcription": "Text eins neu"},
            {"page": 4, "page_position": 4, "transcription": "Text zwei neu"},
        ],
    })
    assert out.get("ok"), out
    pages = load(path)["result"]["pages"]
    assert pages[0]["transcription"] == ""
    assert pages[0]["type"] == "color_chart"
    assert pages[1]["transcription"] == "Text eins neu"
    assert pages[2]["transcription"] == ""
    assert pages[2]["type"] == "color_chart"
    assert pages[3]["transcription"] == "Text zwei neu"


# --- Befund 8: Optimistic concurrency, edited_pages union, notes history, field preservation ---


def test_edit_rejects_a_stale_revision(result_file):
    """Two callers start from the same state; the second must not overwrite the first."""
    seen = revision(load(result_file))
    first = edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "expected_revision": seen,
        "pages": [{"page_position": 1, "transcription": "neuer Stand"}],
        "reviewed_by": "reviewer-a",
    })
    assert first.get("ok"), first

    stale = edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "expected_revision": seen,
        "pages": [{"page_position": 1, "transcription": "alter Stand"}],
        "reviewed_by": "reviewer-b",
    })
    assert "error" in stale
    assert stale.get("status_code") == 409
    assert stale.get("conflict") is True
    assert load(result_file)["result"]["pages"][0]["transcription"] == "neuer Stand"

    fresh = edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "expected_revision": first["revision"],
        "pages": [{"page_position": 2, "transcription": "zweite Seite korrigiert"}],
        "reviewed_by": "reviewer-b",
    })
    assert fresh.get("ok"), fresh
    assert load(result_file)["result"]["pages"][1]["transcription"] == "zweite Seite korrigiert"


def test_approve_rejects_a_stale_revision(result_file):
    seen = revision(load(result_file))
    first = approve({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "expected_revision": seen,
        "status": "approved",
        "reviewed_by": "reviewer-a",
    })
    assert first.get("ok"), first

    stale = approve({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "expected_revision": seen,
        "status": "gt_verified",
        "reviewed_by": "reviewer-b",
    })
    assert "error" in stale
    assert stale.get("status_code") == 409
    assert load(result_file)["review"]["status"] == "approved"


def test_edit_merges_edited_pages_union_sorted(result_file):
    """Consecutive single-page edits merge into a sorted unique union in review.edited_pages."""
    approve({**REQUEST, "status": "approved"})
    edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [{"page_position": 2, "transcription": "zweite neu"}],
    })
    edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [{"page_position": 1, "transcription": "erste neu"}],
    })
    edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [{"page_position": 2, "transcription": "zweite nochmal"}],
    })
    assert load(result_file)["review"]["edited_pages"] == [1, 2]


def test_edit_and_approve_preserve_unrelated_review_and_top_level_fields(result_file):
    """Extra review fields and top-level quality_signals survive edits and approvals."""
    data = load(result_file)
    data["review"] = {
        "status": "approved",
        "edited_pages": [2],
        "reviewed_by": "prior",
        "reviewed_at": "2026-10-01T00:00:00+00:00",
        "source_check_status": "checked",
        "custom_flag": True,
    }
    result_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    out = edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [{"page_position": 1, "transcription": "korrigiert"}],
        "reviewed_by": "test-reviewer",
    })
    assert out.get("ok"), out
    after_edit = load(result_file)
    assert after_edit["review"]["source_check_status"] == "checked"
    assert after_edit["review"]["custom_flag"] is True
    assert after_edit["review"]["edited_pages"] == [1, 2]
    assert after_edit["quality_signals"] == BASE_RESULT["quality_signals"]

    out2 = approve({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "status": "gt_verified",
        "reviewed_by": "test-reviewer",
    })
    assert out2.get("ok"), out2
    after_approve = load(result_file)
    assert after_approve["review"]["source_check_status"] == "checked"
    assert after_approve["review"]["custom_flag"] is True
    assert after_approve["review"]["edited_pages"] == [1, 2]
    assert after_approve["quality_signals"] == BASE_RESULT["quality_signals"]


# --- approvals whose reviewer was not recorded ---


@pytest.fixture
def unrecorded_file(result_file):
    data = load(result_file)
    data["review"] = {
        "status": "approved", "edited_pages": [], "reviewed_by": "tool default",
        "reviewed_at": "2026-04-02T12:47:11Z", "reviewer_recorded": False,
    }
    result_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return result_file


def test_note_goes_only_with_an_approval_under_a_given_name(unrecorded_file):
    edit({**REQUEST, **FIRST_PAGE})
    assert load(unrecorded_file)["review"]["reviewer_recorded"] is False
    # the server fills in its own default name, which proves nothing about the reviewer
    approve({"object_id": OBJECT_ID, "collection": COLLECTION, "status": "approved"})
    assert load(unrecorded_file)["review"]["reviewer_recorded"] is False
    approve({**REQUEST, "status": "approved"})
    review = load(unrecorded_file)["review"]
    assert "reviewer_recorded" not in review
    assert review["reviewed_by"] == "test-reviewer"


def test_unrecorded_reviewer_is_no_human_reference_and_named_in_tei():
    from export_tei import build_tei
    from report_cer_confirmed import measure_object

    review = {"status": "approved", "reviewer_recorded": False}
    pages = [{"page": 1, "transcription": "Text"}]
    assert measure_object({"review": review, "result": {"pages": pages}}) is None
    assert "transcription approved, reviewer not recorded" in build_tei({"review": review})
    assert "reviewer not recorded" not in build_tei({"review": {"status": "approved"}})
