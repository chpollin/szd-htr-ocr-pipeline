"""Trust-tier transitions in the review API (pipeline/serve.py).

Four tiers are stored, not derived: gt_verified, approved, agent_verified, and
the absent review block. These tests pin the three properties the project makes
claims about: only known statuses are written, the machine-generated text
survives a human correction in transcription_llm plus edit_history, and the
review status stays separate from model confidence and quality signals.
"""

import json

import pytest

import serve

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


@pytest.mark.parametrize("status", ["gt_verified", "approved", "agent_verified"])
def test_approve_writes_each_known_tier(result_file, status):
    out = serve.handle_approve({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "status": status, "reviewed_by": "test-reviewer",
    })
    assert out.get("ok"), out
    assert load(result_file)["review"]["status"] == status


def test_approve_rejects_unknown_tier(result_file):
    out = serve.handle_approve({
        "object_id": OBJECT_ID, "collection": COLLECTION, "status": "verified",
    })
    assert "error" in out
    assert "review" not in load(result_file)


def test_agent_tier_records_the_verifying_model(result_file):
    serve.handle_approve({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "status": "agent_verified", "agent_model": "claude-opus-4-6",
        "errors_found": 2, "reviewed_by": "test-agent",
    })
    review = load(result_file)["review"]
    assert review["agent_model"] == "claude-opus-4-6"
    assert review["errors_found"] == 2


def test_edit_preserves_the_machine_state_and_logs_provenance(result_file):
    serve.handle_edit({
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
        serve.handle_edit({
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
    serve.handle_edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [{"page": 1, "transcription": "maschinelle Fassung"}],
    })
    page = load(result_file)["result"]["pages"][0]
    assert "edit_history" not in page
    assert "transcription_llm" not in page


def test_edit_path_cannot_claim_the_agent_tier(result_file):
    """A human edit is never recorded as agent verification."""
    serve.handle_edit({
        "object_id": OBJECT_ID, "collection": COLLECTION, "status": "agent_verified",
        "pages": [{"page": 1, "transcription": "korrigierte Fassung"}],
    })
    assert load(result_file)["review"]["status"] == "approved"


def test_tier_stays_separate_from_confidence_and_signals(result_file):
    """No aggregation: approving an object leaves the other judgements untouched."""
    serve.handle_approve({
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
        out = serve.handle_approve({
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

    out = serve.handle_edit({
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
    out = serve.handle_edit({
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

    out = serve.handle_edit({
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
    out = serve.handle_edit({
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


def test_edit_rejects_stale_expected_reviewed_at_with_409(result_file):
    """Saving with a stale expected_reviewed_at returns 409 without overwriting."""
    first = serve.handle_edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "expected_reviewed_at": None,
        "pages": [{"page_position": 1, "transcription": "neuer Stand"}],
        "reviewed_by": "reviewer-a",
    })
    assert first.get("ok"), first
    assert first.get("reviewed_at")

    # Second caller still holds None (or an older timestamp) -> 409 Conflict
    stale = serve.handle_edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "expected_reviewed_at": None,
        "pages": [{"page_position": 1, "transcription": "alter Stand"}],
        "reviewed_by": "reviewer-b",
    })
    assert "error" in stale
    assert stale.get("status_code") == 409
    assert stale.get("conflict") is True
    assert load(result_file)["result"]["pages"][0]["transcription"] == "neuer Stand"

    # With the fresh reviewed_at token, saving succeeds
    fresh = serve.handle_edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "expected_reviewed_at": first["reviewed_at"],
        "pages": [{"page_position": 2, "transcription": "zweite Seite korrigiert"}],
        "reviewed_by": "reviewer-b",
    })
    assert fresh.get("ok"), fresh
    assert load(result_file)["result"]["pages"][1]["transcription"] == "zweite Seite korrigiert"


def test_approve_rejects_stale_expected_reviewed_at_with_409(result_file):
    first = serve.handle_approve({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "expected_reviewed_at": None,
        "status": "approved",
        "reviewed_by": "reviewer-a",
    })
    assert first.get("ok"), first
    assert first.get("reviewed_at")

    stale = serve.handle_approve({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "expected_reviewed_at": "2020-01-01T00:00:00+00:00",
        "status": "gt_verified",
        "reviewed_by": "reviewer-b",
    })
    assert "error" in stale
    assert stale.get("status_code") == 409
    assert load(result_file)["review"]["status"] == "approved"


def test_edit_merges_edited_pages_union_sorted(result_file):
    """Consecutive single-page edits merge into a sorted unique union in review.edited_pages."""
    serve.handle_edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [{"page_position": 2, "transcription": "zweite neu"}],
    })
    serve.handle_edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [{"page_position": 1, "transcription": "erste neu"}],
    })
    serve.handle_edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [{"page_position": 2, "transcription": "zweite nochmal"}],
    })
    assert load(result_file)["review"]["edited_pages"] == [1, 2]


def test_edit_notes_only_updates_when_changed_and_records_history(result_file):
    """Unchanged notes create no history; changed notes update rp['notes'] and append history."""
    # Unchanged notes (same empty string)
    serve.handle_edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [{"page_position": 1, "transcription": "maschinelle Fassung", "notes": ""}],
    })
    page = load(result_file)["result"]["pages"][0]
    assert "edit_history" not in page

    # Changed notes
    serve.handle_edit({
        "object_id": OBJECT_ID, "collection": COLLECTION,
        "pages": [{"page_position": 1, "notes": "Bleistiftvermerk am Rand"}],
        "reviewed_by": "test-reviewer",
    })
    page = load(result_file)["result"]["pages"][0]
    assert page["notes"] == "Bleistiftvermerk am Rand"
    assert len(page["edit_history"]) == 1
    entry = page["edit_history"][0]
    assert entry["field"] == "notes"
    assert entry["original_notes"] == ""
    assert entry["edited_by"] == "test-reviewer"
    assert entry["source"] == "human"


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

    out = serve.handle_edit({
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

    out2 = serve.handle_approve({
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


@pytest.mark.parametrize("handler, extra", [
    (serve.handle_approve, {}),
    (serve.handle_edit, {"pages": [{"page": 1, "transcription": "geprüfte Fassung"}]}),
])
def test_note_goes_only_when_a_reviewer_gives_a_name(unrecorded_file, handler, extra):
    request = {"object_id": OBJECT_ID, "collection": COLLECTION, **extra}
    assert handler(dict(request)).get("ok")
    # the server filled in its own default name, which proves nothing about the reviewer
    assert load(unrecorded_file)["review"]["reviewer_recorded"] is False

    assert handler({**request, "reviewed_by": "test-reviewer"}).get("ok")
    review = load(unrecorded_file)["review"]
    assert "reviewer_recorded" not in review
    assert review["reviewed_by"] == "test-reviewer"
    assert review["status"] == "approved"


def test_unrecorded_reviewer_is_no_human_reference_and_named_in_tei():
    from export_tei import build_tei
    from report_cer_confirmed import measure_object

    review = {"status": "approved", "reviewer_recorded": False}
    pages = [{"page": 1, "transcription": "Text"}]
    assert measure_object({"review": review, "result": {"pages": pages}}) is None
    assert "transcription approved, reviewer not recorded" in build_tei({"review": review})
    assert "reviewer not recorded" not in build_tei({"review": {"status": "approved"}})
