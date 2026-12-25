"""The transcription run: what is stored, what is left alone, which scan a text belongs to.

A fake stands in for the model, so no key and no network is needed.
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "pipeline"))

import transcribe  # noqa: E402

COLLECTION = "lebensdokumente"
OBJECT_ID = "o_szd.72"
OLD, NEW = "gemini-3.1-flash-lite-preview", "new-model"


def _page(number, text, **more):
    return {"page": number, "transcription": text, "notes": "", **more}


def _answer(*pages, **more):
    return json.dumps({"pages": list(pages), "confidence": "high", **more})


@pytest.fixture
def run(tmp_path, monkeypatch):
    """run(scans, answers) transcribes OBJECT_ID; returns (success, stored result or None)."""
    results = tmp_path / "results" / COLLECTION
    results.mkdir(parents=True)
    folder = tmp_path / "backup" / transcribe.COLLECTIONS[COLLECTION]["subdir"] / OBJECT_ID
    (folder / "images").mkdir(parents=True)
    monkeypatch.setattr(transcribe, "BACKUP_ROOT", tmp_path / "backup")
    monkeypatch.setattr(transcribe, "RESULTS_BASE", tmp_path / "results")
    monkeypatch.setattr(transcribe, "results_dir_for", lambda collection: results)
    monkeypatch.setattr(transcribe, "MODEL", NEW)
    monkeypatch.setattr("result_files.MODEL", NEW)
    monkeypatch.setattr(transcribe, "make_client", lambda: None)
    monkeypatch.setattr(transcribe, "image_part", lambda data: None)
    monkeypatch.setattr(transcribe.time, "sleep", lambda seconds: None)

    def go(scans, answers, urls=None, **options):
        for n in scans:
            (folder / "images" / f"IMG_{n}.jpg").write_bytes(b"")
        images = [{"url": f"http://x/IMG.{n}"} for n in range(1, (urls or max(scans)) + 1)]
        (folder / "metadata.json").write_text(json.dumps({"title": "T", "images": images}), "utf-8")
        queue = list(answers)

        def call(client, parts, object_id, label="", **kwargs):
            text = queue.pop(0)
            return text, text is not None

        monkeypatch.setattr(transcribe, "_call_api", call)
        success = transcribe.transcribe_object(OBJECT_ID, COLLECTION, chunk_delay=0, **options)
        assert not queue, "fewer calls than expected"
        path = results / f"{OBJECT_ID}_{NEW}.json"
        return success, json.loads(path.read_text("utf-8")) if path.exists() else None

    go.results = results
    return go


def _store(run, model=OLD, pages=(), **more):
    path = run.results / f"{OBJECT_ID}_{model}.json"
    data = {
        "object_id": OBJECT_ID, "collection": COLLECTION, "model": model,
        "metadata": {"images": ["a"] * len(pages)}, "result": {"pages": list(pages)}, **more,
    }
    path.write_text(json.dumps(data), "utf-8")
    return path


def _texts(stored):
    return [(p["page"], p["transcription"]) for p in stored["result"]["pages"]]


def test_result_holds_model_time_and_text(run):
    success, stored = run([1, 2], [_answer(_page(1, "eins"), _page(2, "zwei"))])
    assert success and stored["model"] == NEW and stored["transcribed_at"]
    assert _texts(stored) == [(1, "eins"), (2, "zwei")]
    assert stored["quality_signals"]["transcription_status"] == "complete"


def test_skipped_blank_verso_does_not_shift_the_text(run):
    _, stored = run([1, 2, 3], [_answer(_page(1, "eins", image="IMG_1.jpg"), _page(2, "drei", image="IMG_3.jpg"))])
    assert _texts(stored) == [(1, "eins"), (2, ""), (3, "drei")]
    assert stored["quality_signals"]["untranscribed_pages"] == [1]
    assert "page_assignment_unclear" not in stored["quality_signals"]["needs_review_reasons"]


def test_missing_page_without_scan_name_is_marked_as_unclear(run):
    _, stored = run([1, 2, 3], [_answer(_page(1, "eins"), _page(2, "drei?"))])
    assert "page_assignment_unclear" in stored["quality_signals"]["needs_review_reasons"]
    assert stored["quality_signals"]["transcription_status"] == "partial"


def test_printed_page_numbers_and_surplus_pages_lose_no_text(run):
    _, stored = run([1, 2], [_answer(_page(117, "a"), _page(118, "b"), _page(119, "c"))])
    assert _texts(stored) == [(1, "a"), (2, "b")]
    assert [p["transcription"] for p in stored["result"]["unassigned_pages"]] == ["c"]
    assert "page_assignment_unclear" in stored["quality_signals"]["needs_review_reasons"]


def test_list_answer_and_null_text_are_read(run):
    success, stored = run([1, 2], [json.dumps([_page(1, None), _page("2", "zwei")])])
    assert success and _texts(stored) == [(1, ""), (2, "zwei")]


def test_scan_missing_in_the_backup_stays_visible(run):
    _, stored = run([1, 3], [_answer(_page(1, "eins"), _page(3, "drei"))])
    assert _texts(stored) == [(1, "eins"), (2, ""), (3, "drei")]
    assert "fehlt im Bild-Backup" in stored["result"]["pages"][1]["notes"]


def test_limited_run_is_not_complete(run):
    _, stored = run([1, 2], [_answer(_page(1, "eins"))], max_images=1)
    assert stored["quality_signals"]["transcription_status"] == "partial"
    assert len(stored["result"]["pages"]) == 2


def test_failed_run_keeps_the_stored_result(run):
    path = _store(run, NEW, [_page(1, "alt"), _page(2, "alt")])
    before = path.read_bytes()
    for answers in (["kein JSON"] * 2, [None], [_answer(_page(1, "neu", image="IMG_1.jpg"))]):
        success, _ = run([1, 2], answers)
        assert not success and path.read_bytes() == before


def test_better_run_replaces_and_keeps_a_copy(run):
    path = _store(run, NEW, [_page(1, "alt"), {"page": 2, "transcription": "", "notes": transcribe.UNANSWERED_NOTE}])
    before = path.read_bytes()
    success, stored = run([1, 2], [_answer(_page(1, "neu"), _page(2, "neu"))])
    assert success and _texts(stored) == [(1, "neu"), (2, "neu")]
    assert path.with_suffix(".json.bak").read_bytes() == before


def test_all_calls_failed_stores_nothing(run):
    success, stored = run([1, 2, 3], [None, None], chunk_size=2)
    assert not success and stored is None


@pytest.mark.parametrize("more", [
    {"review": {"status": "approved"}},
    {"review": {"status": "agent_verified"}},
    {"consult": [{"page": 1}]},
])
def test_checked_objects_are_protected_from_force(run, more):
    path = _store(run, OLD, [_page(1, "x")], **more)
    stored = json.loads(path.read_text("utf-8"))
    assert transcribe.reason_to_skip(stored, True, False).startswith("geschützt")


@pytest.mark.parametrize("moment", ["before", "during"])
def test_review_made_while_the_batch_runs_is_kept(run, monkeypatch, moment):
    """The choice of the objects lies before the first call, a batch runs for hours."""
    path = _store(run, NEW, [_page(1, "alt")])
    checked = json.loads(path.read_text("utf-8")) | {"review": {"status": "approved"}}

    def approve(*args):
        path.write_text(json.dumps(checked), "utf-8")

    if moment == "before":
        approve()
    else:
        monkeypatch.setattr(transcribe, "make_client", approve)
    run([1], [] if moment == "before" else [_answer(_page(1, "neu"))])
    assert json.loads(path.read_text("utf-8")) == checked


def test_object_checked_meanwhile_counts_neither_as_done_nor_as_failed(run):
    _store(run, NEW, [_page(1, "alt")], review={"status": "approved"})
    assert transcribe.run_batch([{"object_id": OBJECT_ID, "collection": COLLECTION}]) == (0, 0)


def test_correction_protects_too_and_incomplete_selects(run):
    corrected = _page(1, "x", edit_history=[{"source": "human"}])
    stored = json.loads(_store(run, OLD, [corrected]).read_text("utf-8"))
    assert transcribe.reason_to_skip(stored, True, False).startswith("geschützt")
    full = json.loads(_store(run, OLD, [_page(1, "x")]).read_text("utf-8"))
    assert transcribe.reason_to_skip(full, False, True) == "übersprungen"
    assert transcribe.reason_to_skip(full, True, False) == ""
    gap = json.loads(_store(run, OLD, [transcribe.untranscribed_placeholder(1, "x")]).read_text("utf-8"))
    assert transcribe.reason_to_skip(gap, False, True) == ""
    assert transcribe.reason_to_skip(gap, False, False) == "übersprungen"


def test_missing_scan_is_asked_for_again_only_once_it_exists(run):
    """Otherwise every further --incomplete run would pay for the whole object again."""
    _, stored = run([1, 3], [_answer(_page(1, "a"), _page(3, "c"))])
    assert transcribe.is_untranscribed(stored["result"]["pages"][1])
    assert transcribe.reason_to_skip(stored, False, True) == "übersprungen"
    (transcribe._image_folder(OBJECT_ID, COLLECTION) / "IMG_2.jpg").write_bytes(b"")
    assert transcribe.reason_to_skip(stored, False, True) == ""


def _main(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["transcribe.py", *args])
    transcribe.main()


def test_model_switch_does_not_read_the_corpus_again(run, monkeypatch, capsys):
    _store(run, OLD, [_page(1, "x")])
    (transcribe.BACKUP_ROOT / transcribe.COLLECTIONS[COLLECTION]["subdir"] / OBJECT_ID / "metadata.json").write_text("{}")
    monkeypatch.setattr(transcribe, "GOOGLE_API_KEY", "test")
    monkeypatch.setattr(transcribe, "transcribe_object", lambda *a, **k: pytest.fail("transcribed again"))
    _main(monkeypatch, OBJECT_ID, "-c", COLLECTION)
    assert "1 übersprungen" in capsys.readouterr().out


def test_missing_model_and_missing_backup_stop_the_run(run, monkeypatch, tmp_path):
    monkeypatch.setattr(transcribe, "GOOGLE_API_KEY", "test")
    monkeypatch.setattr(transcribe, "MODEL", "")
    with pytest.raises(SystemExit, match="HTR_MODEL"):
        _main(monkeypatch, "-c", COLLECTION)
    monkeypatch.setattr(transcribe, "MODEL", NEW)
    monkeypatch.setattr(transcribe, "BACKUP_ROOT", tmp_path / "nowhere")
    with pytest.raises(SystemExit, match="SZD_BACKUP_ROOT"):
        _main(monkeypatch, "-c", COLLECTION)


def test_failures_set_the_exit_code(run, monkeypatch):
    monkeypatch.setattr(transcribe, "GOOGLE_API_KEY", "test")
    monkeypatch.setattr(transcribe, "transcribe_object", lambda *a, **k: False)
    with pytest.raises(SystemExit) as stop:
        _main(monkeypatch, OBJECT_ID, "-c", COLLECTION)
    assert stop.value.code == 1


def test_refused_key_stops_the_batch(monkeypatch):
    calls = []

    def refuse(*args):
        calls.append(args)
        raise transcribe.ApiRefusedError("403")

    monkeypatch.setattr(transcribe, "transcribe_object", refuse)
    objects = [{"object_id": f"o_szd.{n}", "collection": COLLECTION} for n in range(3)]
    assert transcribe.run_batch(objects, 0) == (0, 3)
    assert len(calls) == 1
