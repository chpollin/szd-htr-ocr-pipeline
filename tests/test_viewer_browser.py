"""The viewer in a real browser, public and with the local review server.

docs/app.js and docs/app.css have no build step and no unit seam, and layout
faults show only on a rendered page. Playwright stays optional: without it, or
without an installed Chromium, these tests are skipped.
"""

import functools
import http.server
import json
import os
import re
import shutil
import threading
from types import SimpleNamespace

import pytest

import build_viewer_data
import reviewer
import serve
from fixed_state import UNRECORDED_REVIEW, as_transcribed
from quality_signals import UNANSWERED_NOTE
from result_files import read_json, revision, write_json

sync_api = pytest.importorskip("playwright.sync_api")
# On a busy machine the browser at times stands still for almost the default five seconds.
sync_api.expect.set_options(timeout=20_000)

SUFFIX = "_gemini-3.1-flash-lite-preview"
VALID = f"#view/o_szd.701{SUFFIX}/1"
CHART = f"o_szd.3049{SUFFIX}"
DUPLICATE = f"o_szd.351{SUFFIX}"
UNRECORDED = f"o_szd.137{SUFFIX}"
FAILED = f"o_szd.209{SUFFIX}"
AGENT = f"o_szd.1079{SUFFIX}"
UNANSWERED = f"o_szd.2312{SUFFIX}"
PHONE = {"width": 390, "height": 844}


@pytest.fixture(scope="module")
def site_docs(repo_root, tmp_path_factory):
    """The published viewer, with the objects named here in a fixed state."""
    docs = tmp_path_factory.mktemp("site") / "docs"
    shutil.copytree(repo_root / "docs", docs)
    unchecked = {"reviewStatus": None, "needsReview": False, "needsReviewReasons": []}
    fixed = {
        VALID.split("/")[1]: unchecked,
        CHART: unchecked | {"needsReview": True, "needsReviewReasons": ["language_mismatch"]},
        UNANSWERED: unchecked,
        UNRECORDED: {"reviewStatus": "approved", "reviewerRecorded": False},
        AGENT: {"reviewStatus": "agent_verified"},
    }
    catalog = read_json(docs / "catalog.json")
    for entry in catalog["objects"]:
        if entry["id"] in fixed:
            for key in ("reviewerRecorded", "correctedSinceApproval", "groundTruthLapsed", "openConsult"):
                entry.pop(key, None)
            entry.update(fixed[entry["id"]])
    write_json(docs / "catalog.json", catalog)
    for collection in {o["collection"] for o in catalog["objects"] if o["id"] in fixed}:
        data = read_json(docs / "data" / f"{collection}.json")
        for entry in data["objects"]:
            if entry["id"] in fixed:
                as_transcribed(entry)
            if entry["id"] == UNANSWERED:
                entry["pages"][2].update(transcription="", notes=UNANSWERED_NOTE, type="blank")
        write_json(docs / "data" / f"{collection}.json", data)
    return docs


@pytest.fixture(scope="module")
def site(site_docs):
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler, directory=str(site_docs)
    )
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    # A foreign host name, because app.js takes localhost for the review tool.
    yield f"http://viewer.example:{server.server_port}/"
    server.shutdown()


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as p:
        try:
            chromium = p.chromium.launch(
                args=["--host-resolver-rules=MAP viewer.example 127.0.0.1"]
            )
        except sync_api.Error as error:
            if os.environ.get("CI"):
                raise
            pytest.skip(f"Chromium does not start: {error}")
        yield chromium
        chromium.close()


@pytest.fixture
def page(browser):
    context = browser.new_context()
    # No request leaves the machine; GAMS answers like a missing image.
    context.route("https://**/*", lambda route: route.fulfill(status=404))
    yield context.new_page()
    context.close()


def test_viewer_buttons_lie_inside_a_phone_screen(site, page):
    page.set_viewport_size(PHONE)
    page.goto(site + VALID)
    sync_api.expect(page.locator("#pageInfo")).to_contain_text("1 / 8")
    outside = page.evaluate(
        """() => [...document.querySelectorAll('.viewer__nav button')]
            .filter(b => b.offsetParent && b.getBoundingClientRect().right > innerWidth)
            .map(b => b.id)"""
    )
    assert outside == []


@pytest.mark.parametrize("address", ["#catalog", VALID])
def test_nature_of_the_software_is_explained_everywhere(site, page, address):
    """The only place that calls the results unchecked prototype output, also on a phone."""
    page.set_viewport_size(PHONE)
    page.goto(site + address)
    shown = "#transcription" if address == VALID else "#catalogBody tr"
    sync_api.expect(page.locator(shown).first).to_be_visible()
    page.wait_for_function("document.activeElement !== document.body")  # set after loading
    note, view = page.locator("#aboutSoftware"), page.evaluate("document.body.className")
    sync_api.expect(note).to_be_hidden()
    page.get_by_role("button", name="Agentic Research Software").press("Enter")
    sync_api.expect(note).to_contain_text("vor jeder Weiterverwendung zu prüfen")
    sync_api.expect(note.locator("a")).to_be_in_viewport()
    page.keyboard.press("Escape")
    sync_api.expect(note).to_be_hidden()
    # Escape alone leads from an object to the catalogue.
    assert page.evaluate("document.body.className") == view


def test_unknown_object_address_leaves_a_usable_viewer(site, page):
    page.goto(site + VALID)
    sync_api.expect(page.locator("#viewerMeta")).to_contain_text("Reichner")
    page.goto(site + "#view/nonexistent/1")
    viewer = page.locator("#viewer")
    # to_contain_text also finds hidden text, and the message was hidden with the bar.
    sync_api.expect(viewer.get_by_role("heading", name="Objekt nicht gefunden")).to_be_visible()
    sync_api.expect(viewer.get_by_role("link", name="Katalog")).to_be_visible()
    assert viewer.get_by_role("button").count() == 0
    assert "Reichner" not in viewer.inner_text()
    assert "Reichner" not in page.title()
    assert page.locator("#viewer .loading:visible").count() == 0
    # The message used to replace the panels, so no later object could be shown.
    page.goto(site + VALID)
    sync_api.expect(page.locator("#transcription")).to_contain_text("Geehrter Herr")


def test_missing_facsimile_is_named(site, page):
    page.goto(site + f"#view/o_szd.99001{SUFFIX}/1")
    panel = page.locator("#imgPanel")
    sync_api.expect(panel).to_contain_text("kein öffentliches Faksimile verfügbar")
    page.goto(site + f"#view/o_szd.3034{SUFFIX}/1")
    sync_api.expect(panel).to_contain_text("konnte nicht geladen werden")


def test_catalogue_asks_for_no_local_scan(site, page):
    asked = []
    page.on("request", lambda request: asked.append(request.url))
    # The address carries the search. Text typed before the catalogue has loaded
    # is reset by app.js, which made this test fail on a busy machine.
    page.goto(site + "#catalog?q=99001")
    sync_api.expect(page.locator("#catalogBody")).to_contain_text("99001")
    page.wait_for_load_state("networkidle")
    assert [url for url in asked if "/local-image/" in url] == []


def test_viewer_shows_the_scan_of_the_text(site, page, repo_root):
    """A colour chart stands before the last text of this object."""
    asked = []
    page.on("request", lambda request: asked.append(request.url))
    result = as_transcribed(read_json(repo_root / f"results/autographen/{CHART}.json"))
    for viewer_page, position in ((3, 3), (5, 6)):
        page.goto(site + f"#view/{CHART}/{viewer_page}")
        first_words = result["result"]["pages"][position - 1]["transcription"].split()[:3]
        sync_api.expect(page.locator("#transcription")).to_contain_text(" ".join(first_words))
        image = result["metadata"]["images"][position - 1]
        sync_api.expect(page.locator("#faksimile")).to_have_attribute("src", image)
    # The review API exists only beside pipeline/serve.py.
    assert [url for url in asked if "/api/" in url] == []


def test_search_finds_a_shelfmark(site, page):
    page.goto(site)
    sync_api.expect(page.locator("#catalogBody tr").first).to_be_visible()
    page.fill("#searchInput", "sz-aal/b1.124")
    sync_api.expect(page.locator("#resultCount")).to_contain_text("1 von")
    sync_api.expect(page.locator("#catalogBody")).to_contain_text("SZ-AAL/B1.124")


def test_search_typed_while_the_catalogue_loads_is_kept(site, page):
    held = []
    page.route("**/catalog.json", lambda route: held.append(route))
    page.goto(site)
    page.fill("#searchInput", "sz-aal/b1.124")
    held[0].continue_()
    sync_api.expect(page.locator("#resultCount")).to_contain_text("1 von")
    sync_api.expect(page.locator("#searchInput")).to_have_value("sz-aal/b1.124")


def test_only_approvals_with_a_recorded_reviewer_count_as_human_checked(site, page, site_docs):
    catalog = read_json(site_docs / "catalog.json")
    checked = [o for o in catalog["objects"] if o["reviewStatus"] in ("approved", "gt_verified")]
    unrecorded = [o for o in checked if o.get("reviewerRecorded") is False]
    assert unrecorded
    for value, count in (
        ("human_verified", len(checked) - len(unrecorded)),
        ("reviewer_unrecorded", len(unrecorded)),
    ):
        page.goto(site + f"#catalog?review_status={value}")
        sync_api.expect(page.locator("#resultCount")).to_contain_text(f"{count} von")


@pytest.fixture
def review(repo_root, tmp_path, monkeypatch, browser):
    """The review server on a temporary copy of four real objects in a fixed state."""
    results, docs = tmp_path / "results", tmp_path / "docs"
    for folder, name in (
        ("werke", DUPLICATE),
        ("autographen", CHART),
        ("lebensdokumente", UNRECORDED),
        ("werke", FAILED),
    ):
        (results / folder).mkdir(parents=True, exist_ok=True)
        result = as_transcribed(
            read_json(repo_root / "results" / folder / f"{name}.json"),
            UNRECORDED_REVIEW if name == UNRECORDED else None,
        )
        if name == FAILED:
            result["result"] = {"raw": "no usable answer"}
        write_json(results / folder / f"{name}.json", result)
    shutil.copytree(repo_root / "docs", docs, ignore=shutil.ignore_patterns("data", "catalog.json"))
    monkeypatch.setattr(build_viewer_data, "RESULTS_BASE", results)
    monkeypatch.setattr(build_viewer_data, "CATALOG_PATH", docs / "catalog.json")
    monkeypatch.setattr(build_viewer_data, "DATA_DIR", docs / "data")
    build_viewer_data.build()

    monkeypatch.setattr(serve, "RESULTS_BASE", results)
    monkeypatch.setattr(serve, "DOCS_DIR", docs)
    monkeypatch.setattr(serve, "git_status_results", lambda: {"ok": True, "modified": 0})
    monkeypatch.setattr(reviewer, "_cached_default", "test-reviewer")
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), serve.SZDHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    context = browser.new_context()
    context.route("https://**/*", lambda route: route.fulfill(status=404))
    # Someone who has already given their name in this browser.
    context.add_init_script("localStorage.setItem('szd-htr-reviewer', 'test-reviewer')")
    page = context.new_page()
    page.goto(f"http://127.0.0.1:{server.server_port}/")
    sync_api.expect(page.locator("#workspaceReviewer")).to_contain_text("test-reviewer")

    def show(name: str, viewer_page: int) -> None:
        page.goto(f"http://127.0.0.1:{server.server_port}/#view/{name}/{viewer_page}")
        sync_api.expect(page.locator("#pageInfo")).to_contain_text(f"{viewer_page} /")

    def load(name: str) -> dict:
        return json.loads(next(results.glob(f"*/{name}.json")).read_text(encoding="utf-8"))

    yield SimpleNamespace(
        page=page,
        context=context,
        address=f"http://127.0.0.1:{server.server_port}/",
        results=results,
        show=show,
        load=load,
    )
    context.close()
    server.shutdown()


def _save(page, text: str):
    page.fill("#transcriptionEdit", text)
    with page.expect_response("**/api/edit") as response:
        page.click("#editSaveBtn")
    return response.value


def test_corrections_reach_their_pages(review):
    """Positions 121 and 122 both carry the number 121 in this object."""
    expected = [p["transcription"] for p in review.load(DUPLICATE)["result"]["pages"]]
    review.show(DUPLICATE, 121)
    review.page.click("#editBtn")
    assert _save(review.page, "erste Korrektur").ok
    review.page.click("#nextPageBtn")
    assert _save(review.page, "zweite Korrektur").ok

    result = review.load(DUPLICATE)
    expected[120:122] = ["erste Korrektur", "zweite Korrektur"]
    assert [p["transcription"] for p in result["result"]["pages"]] == expected
    assert "review" not in result
    assert result["result"]["pages"][120]["edit_history"][0]["edited_by"] == "test-reviewer"


def test_correction_is_shown_after_a_reload_and_can_be_corrected_again(review):
    """No rebuild in between, so docs/data still holds the first text."""
    page, texts = review.page, []
    original = review.load(CHART)["result"]["pages"][5]["transcription"]
    review.show(CHART, 5)
    page.click("#editBtn")
    for text in ("erste Korrektur", original, "zweite Korrektur"):
        assert _save(page, text).ok
        texts.append(review.load(CHART)["result"]["pages"][5]["transcription"])
    assert texts == ["erste Korrektur", original, "zweite Korrektur"]

    page.evaluate("localStorage.removeItem('szd-htr-edits')")
    page.reload()
    sync_api.expect(page.locator("#transcription")).to_have_text("zweite Korrektur")
    page.click("#editBtn")
    assert _save(page, "dritte Korrektur").ok
    stored = review.load(CHART)["result"]["pages"][5]
    assert stored["transcription"] == "dritte Korrektur"
    assert [e["original_transcription"] for e in stored["edit_history"]] == [original, *texts]


def test_change_made_elsewhere_is_never_overwritten(review):
    page = review.page

    def change_elsewhere(text: str) -> None:
        _change_elsewhere(6, text)

    def stored() -> str:
        return review.load(CHART)["result"]["pages"][5]["transcription"]

    review.show(CHART, 5)
    page.click("#editBtn")
    assert _save(page, "eigene Fassung").ok
    change_elsewhere("fremde Fassung")
    assert _save(page, "eigene zweite").status == 409
    # The refused text comes back after a reload and is still refused.
    page.reload()
    sync_api.expect(page.locator("#transcription")).to_have_text("eigene zweite")
    page.click("#editBtn")
    assert _save(page, "eigene dritte").status == 409
    assert stored() == "fremde Fassung"

    page.click("#editUndoPageBtn")
    sync_api.expect(page.locator("#transcriptionEdit")).to_have_value("fremde Fassung")
    assert _save(page, "abgeglichen").ok
    assert stored() == "abgeglichen"

    # A saved text of this browser gives way to a newer one.
    change_elsewhere("wieder fremd")
    page.reload()
    sync_api.expect(page.locator("#transcription")).to_have_text("wieder fremd")


def _change_elsewhere(position: int, text: str) -> None:
    """Another user changes the file of CHART without this window."""
    path = serve.RESULTS_BASE / "autographen" / f"{CHART}.json"
    assert serve.handle_edit(
        {
            "object_id": "o_szd.3049",
            "collection": "autographen",
            "expected_revision": revision(read_json(path)),
            "reviewed_by": "other",
            "pages": [{"page_position": position, "transcription": text}],
        }
    ).get("ok")


def _stored(review) -> list[str]:
    return [p["transcription"] for p in review.load(CHART)["result"]["pages"]]


def test_two_windows_keep_both_texts(review):
    """Positions 3 and 6 of one object, each corrected in its own window."""
    first, second = review.page, review.page.context.new_page()
    review.show(CHART, 5)
    second.goto(first.url.replace("/5", "/3"))
    sync_api.expect(second.locator("#pageInfo")).to_contain_text("3 /")
    first.click("#editBtn")
    second.click("#editBtn")
    assert _save(first, "Fenster eins").ok
    assert _save(second, "Fenster zwei").status == 409
    sync_api.expect(second.locator("#toast")).to_contain_text("409")
    message = second.locator("#toast").inner_text()
    assert _save(first, "Fenster eins, zweite Fassung").ok
    assert _stored(review)[5] == "Fenster eins, zweite Fassung"

    # The first window has stored its own state since. The refused text is still there.
    second.reload()
    sync_api.expect(second.locator("#transcription")).to_have_text("Fenster zwei")
    assert "bleibt aber in diesem Browser" in message


def test_two_unsaved_texts_of_one_page_are_both_kept(review):
    first, second = review.page, review.page.context.new_page()
    review.show(CHART, 5)
    second.goto(first.url)
    for window in (first, second):
        sync_api.expect(window.locator("#pageInfo")).to_contain_text("5 /")
        window.click("#editBtn")
    _change_elsewhere(6, "fremde Fassung")
    assert _save(first, "Fenster eins").status == 409
    assert _save(second, "Fenster zwei").status == 409
    kept = first.evaluate("localStorage.getItem('szd-htr-edits')")
    assert "Fenster eins" in kept
    assert "Fenster zwei" in kept


@pytest.mark.parametrize("button", ["#approveBtn", "#gtVerifyBtn"])
def test_approval_after_a_refused_save_keeps_the_text(review, button):
    page = review.page
    page.on("dialog", lambda dialog: dialog.accept())
    review.show(CHART, 5)
    page.click("#editBtn")
    _change_elsewhere(6, "fremde Fassung")
    assert _save(page, "eigene Fassung").status == 409
    page.fill("#transcriptionEdit", "eigene Fassung, weitergeschrieben")
    page.click(button)
    sync_api.expect(page.locator("#toast")).to_contain_text(
        re.compile("Nicht freigegeben|bitte Seite neu laden!")
    )
    message = page.locator("#toast").inner_text()
    assert _stored(review)[5] == "fremde Fassung"
    assert "review" not in review.load(CHART)
    page.reload()
    sync_api.expect(page.locator("#transcription")).to_have_text(
        "eigene Fassung, weitergeschrieben"
    )
    assert message.startswith("Nicht freigegeben: Auf Seite 5")


@pytest.mark.parametrize("button", ["#approveBtn", "#gtVerifyBtn"])
def test_approval_never_sends_an_outdated_text_with_a_current_one(review, button):
    """Page 3 has a current unsaved text, page 5 one from before a foreign change."""
    page = review.page
    page.on("dialog", lambda dialog: dialog.accept())
    review.show(CHART, 5)
    page.click("#editBtn")
    _change_elsewhere(6, "fremde Fassung")
    assert _save(page, "veraltete Fassung").status == 409
    page.reload()
    review.show(CHART, 3)
    page.route("**/api/edit", lambda route: route.abort())
    page.click("#editBtn")
    page.fill("#transcriptionEdit", "aktuelle Fassung")
    page.click("#editSaveBtn")
    sync_api.expect(page.locator("#toast")).to_contain_text("Keine Antwort auf das Speichern")
    page.unroute("**/api/edit")
    page.click(button)
    sync_api.expect(page.locator("#toast")).to_contain_text(
        re.compile("Nicht freigegeben|freigegeben|bestätigt")
    )
    assert _stored(review)[5] == "fremde Fassung"
    assert "review" not in review.load(CHART)
    sync_api.expect(page.locator("#toast")).to_contain_text("Auf Seite 5")


@pytest.mark.parametrize(
    "button, status", [("#approveBtn", "approved"), ("#gtVerifyBtn", "gt_verified")]
)
def test_approval_stores_the_text_on_the_screen(review, button, status):
    page = review.page
    page.on("dialog", lambda dialog: dialog.accept())
    review.show(CHART, 5)
    page.click("#editBtn")
    page.fill("#transcriptionEdit", "getippt, nicht gespeichert")
    page.click(button)
    sync_api.expect(page.locator(button)).to_have_class(re.compile(r"\bapproved\b"))
    assert _stored(review)[5] == "getippt, nicht gespeichert"
    assert review.load(CHART)["review"]["status"] == status


def test_two_quick_saves_store_the_second_text(review):
    page, held, hold, answers = review.page, [], [True], []
    page.on("response", lambda r: answers.append(r) if "/api/edit" in r.url else None)
    page.route(
        "**/api/edit", lambda route: held.append(route) if hold else route.continue_()
    )
    review.show(CHART, 5)
    page.click("#editBtn")
    page.fill("#transcriptionEdit", "erste Fassung")
    page.click("#editSaveBtn")
    page.fill("#transcriptionEdit", "zweite Fassung")
    page.click("#editSaveBtn")
    page.wait_for_timeout(300)
    hold.clear()
    for route in held:
        route.continue_()
        page.wait_for_timeout(300)
    while len(answers) < 2:
        page.wait_for_timeout(100)
    page.wait_for_timeout(300)
    assert _stored(review)[5] == "zweite Fassung"
    assert page.evaluate("localStorage.getItem('szd-htr-edits')") == "[]"


def test_typing_goes_on_while_a_save_is_under_way(review):
    page, held = review.page, []
    page.route("**/api/edit", lambda route: held.append(route))
    review.show(CHART, 5)
    page.click("#editBtn")
    page.fill("#transcriptionEdit", "gespeichert")
    page.keyboard.press("Control+s")
    page.keyboard.type(", weiter")
    page.wait_for_timeout(200)
    with page.expect_response("**/api/edit"):
        held.pop().continue_()
    page.wait_for_timeout(200)
    page.keyboard.type("getippt")
    sync_api.expect(page.locator("#transcriptionEdit")).to_have_value(
        "gespeichert, weitergetippt"
    )
    assert _stored(review)[5] == "gespeichert"
    page.unroute("**/api/edit")
    with page.expect_response("**/api/edit") as response:
        page.click("#editBtn")
    assert response.value.ok
    assert _stored(review)[5] == "gespeichert, weitergetippt"


def _hold(page, pattern: str) -> list:
    """The first request that matches waits in the returned list."""
    held = []
    page.route(
        pattern, lambda route: route.continue_() if held else held.append(route)
    )
    return held


def _wait_for(page, held: list) -> None:
    while not held:
        page.wait_for_timeout(50)


UNSEEN = "fremd und ungesehen"


@pytest.mark.parametrize("clicks", [["#approveBtn"], ["#editUndoPageBtn", "#approveBtn"]])
def test_approval_covers_only_the_state_seen_at_the_click(review, clicks):
    """The answer to the first click brings a foreign text the user has not seen."""
    page = review.page
    review.show(CHART, 5)
    held = _hold(page, re.compile("/api/(edit|approve)"))
    _change_elsewhere(3, UNSEEN)
    if len(clicks) == 1:
        page.click("#approveBtn")
    else:
        page.click("#editBtn")
        page.fill("#transcriptionEdit", "eigen")
        page.click("#editSaveBtn")
    _wait_for(page, held)
    for selector in clicks:
        page.click(selector)
    held[0].continue_()
    sync_api.expect(page.locator("#toast")).to_contain_text("erneut prüfen")
    page.wait_for_timeout(500)
    assert "review" not in review.load(CHART)


@pytest.mark.parametrize("pause", [40, 150, 400])
@pytest.mark.parametrize("button", ["#approveBtn", "#gtVerifyBtn"])
def test_second_click_does_not_approve_an_unseen_change(review, button, pause):
    """Conflict and reload can be over before the second click of a double click."""
    page, questions = review.page, []

    def answer(dialog):
        if "inzwischen geändert" in dialog.message:
            questions.append(dialog.message)
            dialog.dismiss()
        else:
            dialog.accept()

    page.on("dialog", answer)
    review.show(CHART, 5)
    _change_elsewhere(3, UNSEEN)
    page.click(button)
    page.wait_for_timeout(pause)
    page.click(button)
    page.wait_for_timeout(500)
    assert "review" not in review.load(CHART)
    page.click(button)
    page.wait_for_timeout(300)
    assert "review" not in review.load(CHART)
    assert "Seite 3" in questions[-1]


@pytest.mark.parametrize("button", ["#approveBtn", "#gtVerifyBtn"])
@pytest.mark.parametrize("way", ["save", "undo", "address"])
def test_unseen_change_is_approved_only_after_confirmation(review, button, way):
    page, accept, questions = review.page, [], []

    def answer(dialog):
        if "inzwischen geändert" not in dialog.message:
            dialog.accept()
            return
        questions.append(dialog.message)
        if accept:
            dialog.accept()
        else:
            dialog.dismiss()

    page.on("dialog", answer)
    review.show(CHART, 5)
    page.click("#editBtn")
    _change_elsewhere(3, UNSEEN)
    if way == "address":
        page.evaluate("location.hash = location.hash.replace('/5', '/6')")
        sync_api.expect(page.locator("#pageInfo")).to_contain_text("6 /")
    else:
        assert _save(page, "eigen").status == 409
        page.click("#editUndoPageBtn")
        sync_api.expect(page.locator("#toast")).to_contain_text("zurückgesetzt")
    if way == "save":  # an own save afterwards does not count as having seen page 3
        assert _save(page, "eigen, eingearbeitet").ok
    before = review.load(CHART)
    page.click(button)
    page.wait_for_timeout(300)
    assert len(questions) == 1
    assert review.load(CHART) == before

    accept.append(True)
    page.click(button)
    sync_api.expect(page.locator(button)).to_have_class(re.compile(r"\bapproved\b"))
    assert review.load(CHART)["review"]["reviewed_by"] == "test-reviewer"
    assert len(questions) == 2


def test_viewer_is_usable_after_a_failed_load(review):
    page = review.page
    page.route("**/data/lebensdokumente.json", lambda route: route.abort())
    page.evaluate(f"location.hash = '#view/{UNRECORDED}/1'")
    sync_api.expect(page.locator("#viewerMeta")).to_contain_text("Objekt nicht geladen")
    assert page.evaluate("document.getElementById('viewer').inert") is False
    review.show(CHART, 5)
    page.click("#editBtn")
    assert _save(page, "eigen").ok


def test_viewer_is_usable_when_the_server_does_not_answer(review):
    page = review.page
    review.show(CHART, 5)
    page.route("**/api/object*", lambda route: None)
    page.evaluate(f"location.hash = '#view/{UNRECORDED}/1'")
    sync_api.expect(page.locator("#viewerMeta")).not_to_contain_text("Altmann", timeout=15000)
    assert page.evaluate("document.getElementById('viewer').inert") is False
    # Nobody knows the current state, so nothing can be corrected or approved.
    for button in ("#editBtn", "#approveBtn", "#gtVerifyBtn"):
        sync_api.expect(page.locator(button)).to_be_disabled()
    page.unroute("**/api/object*")
    page.reload()
    sync_api.expect(page.locator("#editBtn")).to_be_enabled()


@pytest.mark.parametrize("button", ["#editSaveBtn", "#discardBtn"])
def test_text_settled_in_another_window_does_not_come_back(review, button):
    """Both windows have loaded the same unsaved text, one stores or discards it."""
    first, dialogs = review.page, []
    entry = [f"{CHART}:4", {"transcription": "offen", "base": revision(review.load(CHART))}]
    stored = _stored(review)[5]
    first.evaluate("e => localStorage.setItem('szd-htr-edits', JSON.stringify([e]))", entry)
    first.reload()
    first.on("dialog", lambda dialog: dialog.accept())
    review.show(CHART, 5)
    second = first.context.new_page()
    second.on("dialog", lambda dialog: (dialogs.append(dialog.type), dialog.accept()))
    second.goto(first.url)
    for window in (first, second):
        sync_api.expect(window.locator("#transcription")).to_have_text("offen")
        window.click("#editBtn")
    first.click(button)
    sync_api.expect(first.locator("#toast")).to_contain_text(
        "Gespeichert" if button == "#editSaveBtn" else "verworfen"
    )
    # The other window drops it without a reload and does not write it back.
    sync_api.expect(second.locator("#transcriptionEdit")).to_have_value(stored)
    second.click("#nextPageBtn")
    second.reload()
    assert dialogs == []
    assert second.evaluate("localStorage.getItem('szd-htr-edits')") == "[]"
    assert _stored(review)[5] == ("offen" if button == "#editSaveBtn" else stored)


def test_approval_after_an_own_save_under_way_is_accepted(review):
    page = review.page
    review.show(CHART, 5)
    page.click("#editBtn")
    held = _hold(page, "**/api/edit")
    page.fill("#transcriptionEdit", "eigen")
    page.click("#editSaveBtn")
    _wait_for(page, held)
    page.click("#approveBtn")
    held[0].continue_()
    sync_api.expect(page.locator("#approveBtn")).to_have_class(re.compile(r"\bapproved\b"))
    assert _stored(review)[5] == "eigen"


def _try_click(page, selector: str) -> None:
    """A user's click at the place of the button, whether it reacts or not."""
    box = page.locator(selector).bounding_box()
    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)


def test_approval_while_a_page_is_loading_covers_no_unseen_text(review):
    page = review.page
    review.show(CHART, 5)
    _change_elsewhere(3, UNSEEN)
    held = _hold(page, "**/api/object*")
    page.evaluate("location.hash = location.hash.replace('/5', '/3')")
    _wait_for(page, held)
    _try_click(page, "#approveBtn")
    held[0].continue_()
    sync_api.expect(page.locator("#transcription")).to_have_text(UNSEEN)
    page.wait_for_timeout(500)
    assert "review" not in review.load(CHART)


def test_buttons_do_not_reach_an_object_that_is_not_shown_yet(review):
    page = review.page
    review.show(UNRECORDED, 1)
    review.show(CHART, 5)
    sync_api.expect(page.locator("#viewerMeta")).to_contain_text("Altmann")
    before = review.load(UNRECORDED)
    held = _hold(page, "**/api/object*")
    page.evaluate(f"location.hash = '#view/{UNRECORDED}/1'")
    _wait_for(page, held)
    _try_click(page, "#approveBtn")
    held[0].continue_()
    sync_api.expect(page.locator("#viewerMeta")).not_to_contain_text("Altmann")
    page.wait_for_timeout(500)
    assert review.load(UNRECORDED) == before
    # The viewer is usable again.
    page.click("#approveBtn")
    sync_api.expect(page.locator("#approveBtn")).to_have_class(re.compile(r"\bapproved\b"))


def test_no_typing_into_the_field_of_the_previous_object(review):
    page = review.page
    review.show(UNRECORDED, 1)
    review.show(CHART, 5)
    page.click("#editBtn")
    page.fill("#transcriptionEdit", "getippt")
    held = _hold(page, "**/api/object*")
    page.evaluate(f"location.hash = '#view/{UNRECORDED}/1'")
    _wait_for(page, held)
    page.keyboard.type(" und verloren")
    field = page.evaluate("document.getElementById('transcriptionEdit')?.value ?? 'getippt'")
    assert field == "getippt"
    assert _stored(review)[5] == "getippt"
    held[0].continue_()


def test_typed_text_survives_a_page_jump(review):
    page = review.page
    review.show(CHART, 5)
    page.click("#editBtn")
    page.fill("#transcriptionEdit", "getippt")
    page.click("#pageInfo")
    page.fill("#pageJumpInput", "3")
    page.keyboard.press("Enter")
    sync_api.expect(page.locator("#pageInfo")).to_contain_text("3 /")
    review.show(CHART, 5)
    sync_api.expect(page.locator("#transcription")).to_have_text("getippt")
    assert _stored(review)[5] == "getippt"


def test_typed_text_survives_a_reload(review):
    page, dialogs = review.page, []
    page.on("dialog", lambda dialog: (dialogs.append(dialog.type), dialog.accept()))
    review.show(CHART, 5)
    page.click("#editBtn")
    page.fill("#transcriptionEdit", "getippt")
    page.reload()
    sync_api.expect(page.locator("#transcription")).to_have_text("getippt")
    assert dialogs == []


def test_full_browser_storage_is_named_and_warned_about(review):
    page, dialogs = review.page, []
    page.on("dialog", lambda dialog: (dialogs.append(dialog.type), dialog.accept()))
    review.show(CHART, 5)
    page.evaluate("() => { Storage.prototype.setItem = () => { throw new DOMException('full'); }; }")
    page.click("#editBtn")
    _change_elsewhere(6, "fremde Fassung")
    assert _save(page, "eigene Fassung").status == 409
    toast = page.locator("#toast")
    sync_api.expect(toast).to_contain_text("nur in diesem Fenster")
    page.click("#approveBtn")
    sync_api.expect(toast).to_contain_text("Nicht freigegeben")
    sync_api.expect(toast).to_contain_text("nur in diesem Fenster")
    sync_api.expect(page.locator("#transcriptionEdit")).to_have_value("eigene Fassung")
    assert dialogs == ["confirm"]  # the approval asks about the foreign change
    page.reload()
    assert dialogs == ["confirm", "beforeunload"]


def test_discarding_asks_first(review):
    page, answers = review.page, [False, True]
    page.on("dialog", lambda d: d.accept() if answers.pop(0) else d.dismiss())
    review.show(CHART, 5)
    page.click("#editBtn")
    _change_elsewhere(6, "fremde Fassung")
    assert _save(page, "eigene Fassung").status == 409
    page.click("#discardBtn")
    page.wait_for_timeout(200)
    sync_api.expect(page.locator("#transcriptionEdit")).to_have_value("eigene Fassung")
    page.click("#discardBtn")
    sync_api.expect(page.locator("#transcription")).to_have_text("fremde Fassung")
    assert answers == []


def test_approving_again_stores_the_text_typed_since(review):
    page, button = review.page, review.page.locator("#approveBtn")
    review.show(CHART, 5)
    button.click()
    sync_api.expect(button).to_have_class(re.compile(r"\bapproved\b"))
    page.click("#editBtn")
    page.fill("#transcriptionEdit", "nach der Freigabe")
    button.click()
    page.wait_for_timeout(500)
    assert _stored(review)[5] == "nach der Freigabe"
    sync_api.expect(button).to_have_class(re.compile(r"\bapproved\b"))


def test_late_conflict_leaves_the_typed_text(review):
    page = review.page
    review.show(CHART, 5)
    page.click("#editBtn")
    _change_elsewhere(6, "fremde Fassung")
    held = _hold(page, "**/api/approve")
    page.click("#approveBtn")
    _wait_for(page, held)
    page.fill("#transcriptionEdit", "weitergetippt")
    held[0].continue_()
    sync_api.expect(page.locator("#toast")).to_contain_text("erneut prüfen")
    sync_api.expect(page.locator("#transcriptionEdit")).to_have_value("weitergetippt")
    assert _save(page, "weitergetippt").status == 409


def test_stored_texts_of_an_older_version_are_not_shown_as_unsaved(review):
    page = review.page
    entry = {"transcription": "damals gespeichert", "notes": "", "base": None, "saved": True}
    page.evaluate(
        "entries => localStorage.setItem('szd-htr-edits', JSON.stringify(entries))",
        [[f"{CHART}:4", entry]],
    )
    _change_elsewhere(6, "fremde Fassung")
    page.reload()
    review.show(CHART, 5)
    sync_api.expect(page.locator("#transcription")).to_have_text("fremde Fassung")


def test_reset_waits_for_a_save_under_way(review):
    page = review.page
    original = _stored(review)[5]
    review.show(CHART, 5)
    page.click("#editBtn")
    held = _hold(page, "**/api/edit")
    page.fill("#transcriptionEdit", "Versehen")
    page.click("#editSaveBtn")
    _wait_for(page, held)
    page.click("#editUndoPageBtn")
    page.wait_for_timeout(200)
    with page.expect_response("**/api/edit"):
        held[0].continue_()
    page.wait_for_timeout(300)
    sync_api.expect(page.locator("#transcriptionEdit")).to_have_value(original)
    with page.expect_response("**/api/edit") as response:
        page.click("#editSaveBtn")
    assert response.value.ok
    assert _stored(review)[5] == original


def test_typed_text_survives_leaving_the_page_by_address(review):
    page = review.page
    review.show(CHART, 5)
    page.click("#editBtn")
    page.fill("#transcriptionEdit", "getippt")
    with page.expect_response("**/api/edit") as response:
        page.evaluate("location.hash = '#catalog'")
    assert response.value.ok
    assert _stored(review)[5] == "getippt"


def test_saved_text_can_be_reset(review):
    page = review.page
    original = _stored(review)[5]
    review.show(CHART, 5)
    page.click("#editBtn")
    assert _save(page, "Versehen").ok
    page.click("#editUndoPageBtn")
    sync_api.expect(page.locator("#transcriptionEdit")).to_have_value(original)
    with page.expect_response("**/api/edit") as response:
        page.click("#editSaveBtn")
    assert response.value.ok
    assert _stored(review)[5] == original


def test_approval_records_the_reviewer_and_leaves_the_text(review):
    before = review.load(UNRECORDED)
    assert before["review"]["reviewer_recorded"] is False
    review.show(UNRECORDED, 1)
    with review.page.expect_response("**/api/approve") as response:
        review.page.click("#approveBtn")
    assert response.value.ok
    after = review.load(UNRECORDED)
    assert after["result"] == before["result"]
    assert after["review"]["status"] == "approved"
    assert after["review"]["reviewed_by"] == "test-reviewer"
    assert "reviewer_recorded" not in after["review"]


def test_failed_save_is_reported(review):
    review.show(CHART, 1)
    review.page.click("#editBtn")
    (review.results / "autographen" / f"{CHART}.json").unlink()
    assert not _save(review.page, "Korrektur").ok
    sync_api.expect(review.page.locator("#toast")).to_contain_text("Speichern fehlgeschlagen")


def _status(review, name: str = CHART) -> str | None:
    return (review.load(name).get("review") or {}).get("status")


def test_correction_does_not_approve(review):
    page = review.page
    review.show(CHART, 5)
    page.click("#editBtn")
    assert _save(page, "nur korrigiert").ok
    assert _status(review) is None
    context = page.locator("#viewerContext")
    sync_api.expect(context).to_contain_text("Ungeprüft")
    page.click("#approveBtn")
    sync_api.expect(context).to_contain_text("Mensch-geprüft")
    assert _status(review) == "approved"


def test_correction_of_a_ground_truth_needs_a_new_confirmation(review):
    page = review.page
    page.on("dialog", lambda dialog: dialog.accept())
    review.show(CHART, 5)
    page.click("#gtVerifyBtn")
    context, button = page.locator("#viewerContext"), page.locator("#gtVerifyBtn")
    sync_api.expect(context).to_contain_text("Ground Truth")
    sync_api.expect(button).to_be_disabled()
    page.click("#editBtn")
    assert _save(page, "nachträglich korrigiert").ok
    assert _status(review) == "approved"
    sync_api.expect(context).to_contain_text("Danach korrigiert")
    sync_api.expect(context).not_to_contain_text("Ground Truth")
    button.click()
    sync_api.expect(context).to_contain_text("Ground Truth")
    sync_api.expect(context).not_to_contain_text("Danach korrigiert")
    assert _status(review) == "gt_verified"


def test_status_comes_from_the_result_file_not_from_the_browser(review):
    """Approved here, then taken back in the file, for instance by git."""
    page, path = review.page, serve.RESULTS_BASE / "autographen" / f"{CHART}.json"
    before = path.read_bytes()
    review.show(CHART, 5)
    page.click("#approveBtn")
    sync_api.expect(page.locator("#approveBtn")).to_be_disabled()
    page.goto(page.url.split("#")[0] + "#catalog?review_status=human_verified")
    page.reload()  # the catalogue of the last build does not know the approval
    sync_api.expect(page.locator("#catalogBody")).to_contain_text("SZ-AAL/B1.124")
    path.write_bytes(before)
    page.reload()
    sync_api.expect(page.locator("#resultCount")).to_contain_text("Keine Treffer")
    review.show(CHART, 5)
    sync_api.expect(page.locator("#approveBtn")).to_be_enabled()


def test_approval_can_be_taken_back(review):
    page = review.page
    page.on("dialog", lambda dialog: dialog.accept())
    before = review.load(CHART)
    review.show(CHART, 5)
    sync_api.expect(page.locator("#withdrawBtn")).to_be_hidden()
    page.click("#approveBtn")
    page.click("#withdrawBtn")
    sync_api.expect(page.locator("#toast")).to_contain_text("zurückgenommen")
    assert review.load(CHART) == before
    sync_api.expect(page.locator("#viewerContext")).to_contain_text("Ungeprüft")


def test_text_changed_by_a_script_is_not_overwritten(review):
    """The script leaves review.reviewed_at alone."""
    page, path = review.page, serve.RESULTS_BASE / "autographen" / f"{CHART}.json"
    review.show(CHART, 5)
    page.click("#editBtn")
    result = read_json(path)
    result["result"]["pages"][5]["transcription"] = "vom Skript"
    write_json(path, result)
    assert _save(page, "eigene Fassung").status == 409
    assert _stored(review)[5] == "vom Skript"


@pytest.mark.parametrize("button", ["#approveBtn", "#gtVerifyBtn"])
def test_held_key_does_not_click_again(review, button):
    page = review.page
    page.on("dialog", lambda dialog: dialog.dismiss())
    review.show(CHART, 5)
    allowed = page.evaluate(
        """selector => [false, true].map(repeat => document.querySelector(selector).dispatchEvent(
            new KeyboardEvent('keydown', { key: 'Enter', repeat, cancelable: true, bubbles: true })))""",
        button,
    )
    assert allowed == [True, False]


def test_hanging_save_ends_and_keeps_the_text(review):
    page = review.page
    page.evaluate("AbortSignal.timeout = (real => ms => real.call(AbortSignal, Math.min(ms, 800)))(AbortSignal.timeout)")
    review.show(CHART, 5)
    page.click("#editBtn")
    page.route("**/api/edit", lambda route: None)
    page.fill("#transcriptionEdit", "hängt")
    page.click("#editSaveBtn")
    sync_api.expect(page.locator("#toast")).to_contain_text("Keine Antwort auf das Speichern")
    sync_api.expect(page.locator("#transcriptionEdit")).to_have_value("hängt")
    page.unroute("**/api/edit")
    with page.expect_response("**/api/edit") as response:
        page.click("#editSaveBtn")
    assert response.value.ok
    assert _stored(review)[5] == "hängt"


def test_message_after_a_conflict_says_when_reloading_failed(review):
    page = review.page
    review.show(CHART, 5)
    page.click("#editBtn")
    _change_elsewhere(6, "fremde Fassung")
    page.route("**/api/object*", lambda route: route.abort())
    assert _save(page, "eigene Fassung").status == 409
    sync_api.expect(page.locator("#toast")).to_contain_text("ließ sich aber nicht laden")
    sync_api.expect(page.locator("#toast")).to_contain_text("bleibt aber in diesem Browser")


def test_local_server_without_the_review_api_offers_no_editing(site, page):
    page.goto(site.replace("viewer.example", "127.0.0.1") + VALID)
    sync_api.expect(page.locator("#transcription")).to_contain_text("Geehrter Herr")
    for button in ("#editBtn", "#approveBtn", "#gtVerifyBtn", "#queryBtn"):
        sync_api.expect(page.locator(button)).to_be_hidden()


def test_query_to_an_expert_is_raised_found_and_settled(review):
    page = review.page
    review.show(CHART, 5)
    page.click("#queryBtn")
    page.fill("#queryText", "Zeile 3 <b>unleserlich</b>")
    page.click("#querySubmitBtn")
    queries = page.locator("#viewerQueries")
    sync_api.expect(queries).to_contain_text("Seite 5: Zeile 3 <b>unleserlich</b>")
    page.click("#approveBtn")
    sync_api.expect(page.locator("#viewerContext")).to_contain_text("Mensch-geprüft")
    sync_api.expect(page.locator("#viewerContext")).to_contain_text("Rückfrage offen")
    assert _status(review) == "approved"
    page.goto(page.url.split("#")[0] + "#catalog?note=consult")
    page.reload()
    sync_api.expect(page.locator("#catalogBody")).to_contain_text("SZ-AAL/B1.124")

    review.show(CHART, 1)
    queries.locator("a").click()
    sync_api.expect(page.locator("#pageInfo")).to_contain_text("5 /")
    queries.locator("button").click()
    page.fill("#queryText", "lautet Salzburg")
    page.click("#querySubmitBtn")
    sync_api.expect(queries).to_contain_text("Erledigt")
    sync_api.expect(page.locator("#viewerContext")).not_to_contain_text("Rückfrage offen")
    [query] = review.load(CHART)["consult"]
    assert query["page_position"] == 6
    assert query["answer"] == "lautet Salzburg"
    assert _status(review) == "approved"


@pytest.mark.parametrize("action", ["#approveBtn", "#editSaveBtn"])
def test_query_does_not_carry_the_window_past_a_foreign_change(review, action):
    """The query used to move the window to the state of the other, still showing the old text."""
    page, questions = review.page, []
    page.on("dialog", lambda d: (questions.append(d.message), d.dismiss()))
    review.show(CHART, 5)
    if action == "#editSaveBtn":
        page.click("#editBtn")
        page.fill("#transcriptionEdit", "eigener Text")
    _change_elsewhere(6, "fremder Text")
    page.click("#queryBtn")
    page.fill("#queryText", "Zeile 3")
    page.click("#querySubmitBtn")
    sync_api.expect(page.locator("#toast")).to_contain_text("inzwischen geändert")
    if action == "#approveBtn":
        sync_api.expect(page.locator("#transcription")).to_have_text("fremder Text")
    page.click(action)
    if action == "#editSaveBtn":
        sync_api.expect(page.locator("#toast")).to_contain_text("Konflikt")
    assert _stored(review)[5] == "fremder Text"
    assert _status(review) is None
    assert len(questions) == (action == "#approveBtn")


def test_query_is_sent_once_and_its_text_not_dropped_unasked(review):
    page, held, questions = review.page, [], []
    page.on("dialog", lambda d: (questions.append(d.message), d.dismiss()))
    review.show(CHART, 5)
    page.click("#queryBtn")
    page.fill("#queryText", "Zeile 3")
    for _ in range(3):
        page.keyboard.press("Escape")
    sync_api.expect(page.locator("#queryText")).to_have_value("Zeile 3")
    assert len(questions) == 3
    held = _hold(page, "**/api/consult")
    page.evaluate("submitQuery(); submitQuery()")
    _wait_for(page, held)
    for route in held:
        route.continue_()
    sync_api.expect(page.locator("#queryDialog")).to_be_hidden()
    assert len(review.load(CHART)["consult"]) == 1


def test_circle_of_own_saves_does_not_freeze_the_viewer(review):
    """Approve and withdraw lead back to the first revision."""
    page = review.page
    review.show(CHART, 5)
    page.click("#approveBtn")
    sync_api.expect(page.locator("#withdrawBtn")).to_be_visible()
    page.once("dialog", lambda d: d.accept())
    page.click("#withdrawBtn")
    sync_api.expect(page.locator("#withdrawBtn")).to_be_hidden()
    page.set_default_timeout(5000)
    steps = page.evaluate(
        """id => {
            const [from] = [...ownSaves.keys()].filter(k => k.startsWith(id)).map(k => k.split('|')[1]);
            getObjectDetail(state.catalog.find(o => o.id === id)).revision = 'foreign';
            // A plain call would hang the test run on the old code, so count the steps.
            const get = Map.prototype.get; let n = 0;
            ownSaves.get = function (k) { if (++n > 50) throw new Error('circle'); return get.call(this, k); };
            afterOwnSaves(id, from);
            return n;
        }""",
        CHART,
    )
    assert steps == 2


def test_other_words_in_a_second_window_leave_the_text_of_the_first(review):
    first = review.page
    review.show(CHART, 5)
    first.click("#editBtn")
    first.fill("#transcriptionEdit", "Text aus Fenster eins")
    while "Fenster eins" not in (first.evaluate("localStorage.getItem('szd-htr-edits')") or ""):
        first.wait_for_timeout(50)
    second = review.context.new_page()
    second.goto(first.url)
    sync_api.expect(second.locator("#transcription")).to_have_text("Text aus Fenster eins")
    second.click("#editBtn")
    second.fill("#transcriptionEdit", "Text aus Fenster zwei")
    while "Fenster zwei" not in (second.evaluate("localStorage.getItem('szd-htr-edits')") or ""):
        second.wait_for_timeout(50)
    first.wait_for_timeout(300)  # the storage event
    sync_api.expect(first.locator("#transcriptionEdit")).to_have_value("Text aus Fenster eins")
    kept = first.evaluate("localStorage.getItem('szd-htr-edits')")
    assert "Fenster eins" in kept and "Fenster zwei" in kept


def test_idle_window_does_not_bring_back_an_earlier_version(review):
    """It has loaded the text half typed; the other window types on, stores and approves."""
    page = review.page
    review.show(CHART, 5)
    page.click("#editBtn")
    page.fill("#transcriptionEdit", "halb")
    while "halb" not in (page.evaluate("localStorage.getItem('szd-htr-edits')") or ""):
        page.wait_for_timeout(50)
    idle = review.context.new_page()
    idle.goto(review.address)
    sync_api.expect(idle.locator("#unsavedNotice")).to_contain_text("Nicht gespeicherte Texte")
    page.fill("#transcriptionEdit", "halb fertig")
    page.click("#approveBtn")
    sync_api.expect(page.locator("#approveBtn")).to_contain_text("Freigegeben")
    page.wait_for_timeout(300)  # storage events in both directions
    assert page.evaluate("localStorage.getItem('szd-htr-edits')") == "[]"
    assert idle.evaluate("state.editedTranscriptions.size") == 0


def test_late_answer_leaves_the_next_query_open(review):
    page = review.page
    held = _hold(page, "**/api/consult")
    review.show(CHART, 5)
    page.click("#queryBtn")
    page.fill("#queryText", "erste")
    page.click("#querySubmitBtn")
    _wait_for(page, held)
    page.once("dialog", lambda d: d.accept())
    page.keyboard.press("Escape")
    page.click("#queryBtn")
    page.fill("#queryText", "zweite")
    held[0].continue_()
    sync_api.expect(page.locator("#toast")).to_contain_text("Rückfrage gespeichert")
    sync_api.expect(page.locator("#queryText")).to_have_value("zweite")


def test_escape_after_a_failed_query_asks_too(review):
    page, questions = review.page, []
    page.on("dialog", lambda d: (questions.append(d.message), d.dismiss()))
    page.route("**/api/consult", lambda route: route.fulfill(status=500, json={"error": "x"}))
    review.show(CHART, 5)
    page.click("#queryBtn")
    page.fill("#queryText", "Zeile 3")
    page.click("#querySubmitBtn")
    sync_api.expect(page.locator("#toast")).to_contain_text("fehlgeschlagen")
    page.evaluate("document.activeElement.blur()")
    page.keyboard.press("Escape")
    sync_api.expect(page.locator("#queryText")).to_have_value("Zeile 3")
    sync_api.expect(page.locator("#queryDialog")).to_be_visible()
    assert len(questions) == 1


def test_saving_without_a_change_does_not_claim_a_save(review):
    page = review.page
    review.show(CHART, 5)
    page.click("#editBtn")
    page.click("#editSaveBtn")
    sync_api.expect(page.locator("#toast")).to_contain_text("Keine Änderung zu speichern")


def test_failed_collection_data_does_not_leave_the_previous_object(review):
    page = review.page
    review.show(CHART, 5)
    page.click("#approveBtn")
    sync_api.expect(page.locator("#approveBtn")).to_contain_text("Freigegeben")
    page.route("**/data/werke.json", lambda route: route.fulfill(status=500))
    page.goto(f"{review.address}#view/{DUPLICATE}/1")
    sync_api.expect(page.locator("#viewerMeta")).to_contain_text("Objekt nicht geladen")
    sync_api.expect(page.locator("#approveBtn")).to_be_hidden()
    page.unroute("**/data/werke.json")
    review.show(CHART, 5)
    review.show(DUPLICATE, 1)
    sync_api.expect(page.locator("#approveBtn")).to_be_enabled()


def test_refused_name_attributes_the_correction_to_nobody(review):
    page = review.page
    review.show(CHART, 5)
    page.on("dialog", lambda d: d.dismiss())
    page.evaluate("setReviewer('')")
    page.click("#editBtn")
    assert _save(page, "ohne Namen").ok
    assert review.load(CHART)["result"]["pages"][5]["edit_history"][-1]["edited_by"] == "Unbekannt"


def test_approval_needs_a_confirmed_name(review):
    """The suggestion of the server fills the question and is not taken over unasked."""
    page, answers, asked = review.page, [None, "Vorname Nachname"], []

    def answer(dialog):
        asked.append(dialog.default_value)
        name = answers.pop(0)
        if name is None:
            dialog.dismiss()
        else:
            dialog.accept(name)

    page.on("dialog", answer)
    review.show(UNRECORDED, 1)
    page.click("#editBtn")
    page.evaluate("setReviewer('')")
    before = review.load(UNRECORDED)
    page.click("#approveBtn")
    sync_api.expect(page.locator("#toast")).to_contain_text("Nicht freigegeben")
    assert review.load(UNRECORDED) == before
    page.click("#approveBtn")
    sync_api.expect(page.locator("#toast")).to_contain_text("(Vorname Nachname)")
    assert review.load(UNRECORDED)["review"]["reviewed_by"] == "Vorname Nachname"
    assert asked == ["test-reviewer", "test-reviewer"]


def test_typed_text_is_kept_before_a_crash_and_named_in_the_catalogue(review):
    page = review.page
    review.show(CHART, 5)
    page.click("#editBtn")
    page.fill("#transcriptionEdit", "getippt, dann Absturz")
    while "getippt" not in (page.evaluate("localStorage.getItem('szd-htr-edits')") or ""):
        page.wait_for_timeout(100)
    page.close(run_before_unload=False)
    page = review.context.new_page()
    page.goto(review.address)
    notice = page.locator("#unsavedNotice")
    sync_api.expect(notice).to_contain_text("Nicht gespeicherte Texte")
    notice.locator("a").click()
    sync_api.expect(page.locator("#transcription")).to_have_text("getippt, dann Absturz")


def test_object_with_other_pages_than_the_viewer_cannot_be_approved(review):
    path = serve.RESULTS_BASE / "autographen" / f"{CHART}.json"
    result = read_json(path)
    result["result"]["pages"].append({"page": 99, "transcription": "neu", "type": "content"})
    write_json(path, result)
    review.show(CHART, 5)
    sync_api.expect(review.page.locator("#approveBtn")).to_be_disabled()
    assert "publish.py" in review.page.locator("#approveBtn").get_attribute("data-tooltip")


def _shown_page(page, text: str) -> None:
    sync_api.expect(page.locator("#pageInfo")).to_contain_text(text)


def test_a_low_window_keeps_readable_panels_and_scrolls(site, page):
    page.set_viewport_size({"width": 1280, "height": 400})
    page.goto(site + VALID)
    _shown_page(page, "1 / 8")
    height, scrolls = page.evaluate(
        """() => [document.getElementById('textPanel').clientHeight,
            document.documentElement.scrollHeight > innerHeight]"""
    )
    assert height > 250 and scrolls


def test_browser_shortcuts_stay_with_the_browser(site, page):
    page.goto(site + VALID)
    _shown_page(page, "1 / 8")
    taken = page.evaluate(
        """() => ['r', '+', '-', '0', 'l', 'g', 'ArrowRight'].filter(key => !document.body.dispatchEvent(
            new KeyboardEvent('keydown', {key, ctrlKey: true, bubbles: true, cancelable: true})))"""
    )
    assert taken == []
    assert page.locator("dialog[open]").count() == 0
    _shown_page(page, "1 / 8")


def test_swiping_a_zoomed_scan_does_not_turn_the_page(site, page):
    page.goto(site + VALID)
    _shown_page(page, "1 / 8")
    swipe = """() => {
        const target = document.getElementById('imgPanel');
        const at = x => new Touch({identifier: 1, target, clientX: x, clientY: 200});
        const fire = (type, touches, x) => target.dispatchEvent(new TouchEvent(type,
            {bubbles: true, cancelable: true, touches, changedTouches: [at(x)]}));
        fire('touchstart', [at(300)], 300);
        fire('touchend', [], 100);
    }"""
    page.click("#navZoomInBtn")
    page.evaluate(swipe)
    _shown_page(page, "1 / 8")
    page.click("#navResetBtn")
    page.evaluate(swipe)
    _shown_page(page, "2 / 8")


def test_corrections_are_shown_without_a_second_model(site, page):
    page.goto(site + f"#view/o_szd.2305{SUFFIX}/1")
    sync_api.expect(page.locator("#pageInfo")).to_contain_text("1 /")  # loaded
    page.click("#diffBtn")
    machine, current = page.evaluate(
        """() => {
            const p = getViewerObject(state.currentObjectId).pages[0];
            return [p.transcription_llm, p.transcription];
        }"""
    )
    assert machine != current and "\n" in machine
    columns = page.locator("#diffContent .diff__column")
    for column, text in ((columns.nth(0), machine), (columns.nth(1), current)):
        shown = column.inner_text().split("\n", 1)[1]
        lines = [" ".join(line.split()) for line in shown.strip().splitlines()]
        assert lines == [" ".join(line.split()) for line in text.strip().splitlines()]


def test_consensus_names_the_number_of_compared_pages(site, page):
    page.goto(site + f"#view/o_szd.141{SUFFIX}/2")
    sync_api.expect(page.locator("#viewerContext")).to_contain_text("auf 2 von 83 Seiten")
    page.click("#diffBtn")
    sync_api.expect(page.locator("#diffContent")).to_contain_text("nicht verglichen")


def test_difference_of_two_models_is_never_a_share_above_all(site, page):
    page.goto(site + f"#view/o_szd.206{SUFFIX}/1")
    sync_api.expect(page.locator("#diffBtn")).to_contain_text("über 100 % Abweichung")
    sync_api.expect(page.locator("#viewerContext")).to_contain_text("Unterschied über 100 % auf 3 von 17 Seiten")


def test_page_length_warning_stands_on_its_page(site, page):
    """A colour chart before page 43 is hidden, so the signal counts one further."""
    for number, warned in ((43, 1), (44, 0)):
        page.goto(site + f"#view/o_szd.256{SUFFIX}/{number}")
        _shown_page(page, f"{number} /")
        assert page.locator("#pageInfo .viewer__page-anomaly").count() == warned


@pytest.mark.parametrize("address", ["#stats", "#catalog?collection=werke"])
def test_status_numbers_add_up_to_the_hits_beside_them(site, page, address):
    page.goto(site + address)  # #stats is the former statistics page, now the catalogue
    sync_api.expect(page.locator("#catalogBody tr").first).to_be_visible()
    hits = page.evaluate("state.filteredObjects.length")
    numbers = page.locator("#statusLegend button").evaluate_all(
        "all => all.map(b => [b.dataset.status, Number(b.querySelector('strong').textContent.replace(/\\D/g, ''))])"
    )
    assert sum(number for _, number in numbers) == hits
    for status, number in numbers:
        page.click(f"#statusLegend [data-status={status}]")
        sync_api.expect(page.locator("#resultCount")).to_contain_text(f"{number:,} von".replace(",", "."))
        assert page.locator("#statusLegend button").count() == len(numbers)
    page.click("#statusLegend [aria-pressed=true]")
    assert page.evaluate("state.filteredObjects.length") == hits


def test_hits_and_status_stand_in_one_line(site, page):
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(site)
    sync_api.expect(page.locator("#statusLegend button").first).to_be_visible()
    count, *parts = page.locator("#resultCount, #statusLegend button").evaluate_all(
        "all => all.map(e => { const r = e.getBoundingClientRect(); return (r.top + r.bottom) / 2; })"
    )
    assert all(abs(middle - count) < 4 for middle in parts)


def test_catalogue_values_are_never_read_as_markup(site, page, repo_root):
    catalog = json.loads((repo_root / "docs/catalog.json").read_text(encoding="utf-8"))
    entry = catalog["objects"][0]
    for field in ("collection", "group", "pageCount", "consensusCategory", "classification"):
        entry[field] = f'"><img class="{field}" src="x">'
    page.route("**/catalog.json", lambda route: route.fulfill(json=catalog))
    page.goto(site + f"#catalog?q={entry['pid']}")
    page.wait_for_selector("#catalogBody tr")
    found = page.evaluate("[...document.querySelectorAll('img[src=x]')].map(i => i.className)")
    assert found == []


def test_sorting_by_status_follows_the_shown_status(site, page):
    page.goto(site)
    page.wait_for_selector("#catalogBody tr")
    status = page.locator("th.col-review .catalog__sort")
    status.click()
    first = page.locator("#catalogBody tr").first.locator(".col-review .status-main")
    sync_api.expect(first).to_have_attribute("aria-label", "Ungeprüft")
    status.click()
    sync_api.expect(first).to_have_attribute("aria-label", "Mensch-geprüft")


def test_page_number_beyond_the_object_shows_its_last_page(site, page):
    page.goto(site + f"#view/o_szd.701{SUFFIX}/99")
    _shown_page(page, "8 / 8")


@pytest.mark.parametrize("words", ["jaures", "Jaurès", "w-aa100.0 jaures"])
def test_search_finds_all_words_with_or_without_accents(site, page, words):
    page.goto(site)
    page.wait_for_selector("#catalogBody tr")
    page.fill("#searchInput", words)
    sync_api.expect(page.locator("#catalogBody")).to_contain_text("SZ-AAP/W-AA100.0")


def test_return_from_an_object_keeps_filter_and_place(site, page):
    page.goto(site + "#catalog?collection=werke")
    row = page.locator("#catalogBody tr").nth(30)
    row.scroll_into_view_if_needed()
    before = page.evaluate("scrollY")
    assert before > 0
    row.locator(".col-sig").click()
    _shown_page(page, "/")
    page.click("#backBtn")
    sync_api.expect(page.locator("#filterCollection")).to_have_value("werke")
    page.wait_for_function("before => Math.abs(scrollY - before) < 5", arg=before)


@pytest.mark.parametrize("suffix", ["", "_another-model-1.0"])
def test_link_opens_the_object_whatever_model_it_names(site, page, suffix):
    page.goto(site + f"#view/o_szd.701{suffix}/2")
    _shown_page(page, "2 / 8")


def test_unsaved_text_survives_a_run_with_another_model(review):
    entry = [["o_szd.3049_another-model:4", {"transcription": "getippt", "base": _stored(review)[5]}]]
    review.page.evaluate("text => localStorage.setItem('szd-htr-edits', text)", json.dumps(entry))
    review.page.reload()
    review.show(CHART, 5)
    sync_api.expect(review.page.locator("#transcription")).to_have_text("getippt")


def test_page_without_an_answer_is_not_called_blank(site, page):
    page.goto(site + f"#view/{UNANSWERED}/3")
    _shown_page(page, "Ohne Antwort")
    assert page.locator("#pageInfo .badge-page-blank").count() == 0
    sync_api.expect(page.locator("#textPanel")).to_contain_text("keine Antwort gegeben")


def test_tooltip_appears_on_keyboard_focus_inside_the_window(site, page):
    page.set_viewport_size(PHONE)
    page.goto(site + VALID)
    _shown_page(page, "1 / 8")
    page.locator("#navZoomInBtn").focus()
    page.keyboard.press("Tab")
    tooltip = page.locator("#tooltip")
    sync_api.expect(tooltip).to_be_visible()
    box = tooltip.bounding_box()
    assert box["x"] >= 0 and box["y"] >= 0 and box["x"] + box["width"] <= PHONE["width"]


def test_every_view_has_one_main_heading(site, page):
    for address, view in (("", "catalog"), (VALID, "viewer"), ("#help", "about"), ("#about", "about")):
        page.goto(site + address)
        sync_api.expect(page.locator(f"#{view} h1")).to_have_count(1)


def test_page_jump_by_keyboard_keeps_the_focus(site, page):
    page.goto(site + VALID)
    _shown_page(page, "1 / 8")
    page.locator("#pageInfo button").focus()
    page.keyboard.press("Enter")
    page.fill("#pageJumpInput", "4")
    page.keyboard.press("Enter")
    _shown_page(page, "4 / 8")
    assert page.evaluate("document.activeElement.closest('#pageInfo') !== null")


@pytest.mark.parametrize("way", ["Escape", "#diffBtn", "#prevObjBtn", "#nextObjBtn"])
def test_typed_text_is_stored_on_every_way_out(review, way):
    page = review.page
    review.show(UNRECORDED, 1)
    page.click("#editBtn")
    assert _save(page, "erste Fassung").ok  # the comparison is offered for corrected texts
    page.fill("#transcriptionEdit", "getippt")
    with page.expect_response("**/api/edit") as response:
        if way == "Escape":
            page.locator("#transcriptionEdit").blur()
            page.keyboard.press("Escape")
        else:
            page.click(way)
    assert response.value.ok
    assert review.load(UNRECORDED)["result"]["pages"][0]["transcription"] == "getippt"
    sync_api.expect(page.locator("#transcriptionEdit")).to_have_count(0)
    if way == "#diffBtn":
        sync_api.expect(page.locator("#diffContent")).to_contain_text("getippt")


def test_badges_name_status_and_priority(site, page):
    for name, text, flags in (
        (AGENT, "Agent-geprüft", 0),
        (CHART, "Ungeprüft", 1),
        (VALID.split("/")[1], "Ungeprüft", 0),
    ):
        page.goto(site + f"#catalog?q={name.split('_gemini')[0].replace('o_szd', 'o:szd')}")
        cell = page.locator(f'tr[data-id="{name}"] .col-review')
        sync_api.expect(cell.locator(".status-main")).to_have_attribute("aria-label", text)
        sync_api.expect(cell.locator(".status-note .status--open")).to_have_count(flags)


def test_status_stands_in_one_line_with_explained_icons(site, page):
    """Objects with the most notes used to grow to several lines."""
    page.goto(site)
    sync_api.expect(page.locator("#catalogBody tr").first).to_be_visible()
    most = page.evaluate(
        "state.catalog.reduce((a, b) => (b.needsReviewReasons || []).length > (a.needsReviewReasons || []).length ? b : a).pid"
    )
    for address in (f"q={most}", "review_status=human_verified", "review_status=reviewer_unrecorded"):
        page.goto(site + f"#catalog?{address}")
        cells = page.locator("#catalogBody .col-review .status")
        sync_api.expect(cells.first).to_be_visible()
        assert max(cells.evaluate_all("all => all.map(e => e.offsetHeight)")) < 30
        assert page.locator("#catalogBody .status > :not([aria-label]), #catalogBody .status > :not([data-tooltip])").count() == 0
    drawn = page.locator(".status-icon use").evaluate_all("all => all.every(u => document.querySelector(u.getAttribute('href')))")
    assert drawn


def test_approval_buttons_say_whether_the_text_is_approved(review):
    page = review.page
    page.on("dialog", lambda dialog: dialog.accept())
    review.show(CHART, 5)
    approve, verify = page.locator("#approveBtn"), page.locator("#gtVerifyBtn")
    sync_api.expect(approve).to_have_text("Approve")
    approve.click()
    sync_api.expect(approve).to_have_text("Freigegeben")
    sync_api.expect(verify).to_have_text("GT Verify")
    verify.click()
    sync_api.expect(verify).to_have_text("GT Verified")
    page.click("#editBtn")
    page.fill("#transcriptionEdit", "danach getippt")
    sync_api.expect(approve).to_have_text("Approve")
    sync_api.expect(verify).to_have_text("GT Verify")


def test_object_without_transcription_cannot_be_corrected_or_approved(review):
    page = review.page
    review.show(FAILED, 1)
    sync_api.expect(page.locator("#editStatus")).to_contain_text("keine transkribierten Seiten")
    for button in ("#editBtn", "#approveBtn", "#gtVerifyBtn", "#queryBtn"):
        sync_api.expect(page.locator(button)).to_be_disabled()


def _listed(page) -> list[str]:
    return page.locator("#catalogBody tr").evaluate_all("rows => rows.map(r => r.dataset.id)")


def test_filters_list_exactly_the_matching_objects(site, page, site_docs):
    objects = read_json(site_docs / "catalog.json")["objects"]
    # Objects without a classification are listed under the label of their group.
    group = next(o["groupLabel"] for o in objects if not o["classification"])
    page.goto(site)
    for selector, value, matches in (
        ("#filterCollection", "autographen", lambda o: o["collection"] == "autographen"),
        ("#filterGroup", group, lambda o: (o["classification"] or o["groupLabel"]) == group),
        ("#filterNote", "language_mismatch", lambda o: "language_mismatch" in o["needsReviewReasons"]),
    ):
        expected = {o["id"] for o in objects if matches(o)}
        assert 0 < len(expected) < len(objects)
        sync_api.expect(page.locator("#catalogBody tr").first).to_be_visible()
        page.select_option(selector, value)
        assert set(page.evaluate("state.filteredObjects.map(o => o.id)")) == expected
        assert set(_listed(page)) <= expected
        page.locator("#activeFilters button").click()


@pytest.mark.parametrize(("old", "status", "note"), [
    ("review_status=priority", "unchecked", "signal"),
    ("review=1", "unchecked", "signal"),
    ("review_status=needs_review&reason=language_mismatch", "unchecked", "language_mismatch"),
    ("review_status=unflagged", "unchecked", ""),
    ("review_status=consult", "", "consult"),
    ("review_status=gt_verified", "human_verified", ""),
    ("note=ground_truth", "", "ground_truth"),
])
def test_old_addresses_are_split_into_status_and_note(site, page, old, status, note):
    page.goto(site + f"#catalog?{old}")
    sync_api.expect(page.locator("#resultCount")).not_to_be_empty()
    assert page.evaluate("[state.filters.reviewStatus, state.filters.note]") == [status, note]
    # A note without a match shows nothing instead of everything.
    if note == "consult":
        sync_api.expect(page.locator("#resultCount")).to_have_text("Keine Treffer")


def test_details_of_the_object_stay_open_while_turning_pages(site, page):
    page.goto(site + VALID)
    _shown_page(page, "1 / 8")
    details, toggle = page.locator("#contextDetails"), page.locator("#contextToggle")
    sync_api.expect(details).to_be_hidden()
    toggle.click()
    sync_api.expect(details).to_contain_text("8 Seiten")
    page.click("#nextPageBtn")
    _shown_page(page, "2 / 8")
    sync_api.expect(details).to_be_visible()
    sync_api.expect(toggle).to_have_attribute("aria-expanded", "true")


def test_every_icon_exists(site, page):
    page.goto(site + VALID)
    _shown_page(page, "1 / 8")
    missing = """[...document.querySelectorAll('use')].map(u => u.getAttribute('href'))
        .filter(h => !document.querySelector(h))"""
    assert page.evaluate(missing) == []


def test_help_is_a_part_of_the_project_page(site, page):
    page.goto(site + "#help")
    sync_api.expect(page.locator("#helpTitle")).to_be_in_viewport()
    sync_api.expect(page.locator("#aboutExtent")).to_contain_text("Objekte")


def test_project_page_is_readable_on_a_phone(site, page):
    """The meaning of a status once ran down the page letter by letter."""
    page.set_viewport_size({"width": 360, "height": 740})
    page.goto(site + "#about")
    sync_api.expect(page.locator("#help td").first).to_be_visible()
    assert page.locator("#help td").evaluate_all("all => Math.min(...all.map(e => e.clientWidth))") > 200
    assert page.evaluate("document.documentElement.scrollWidth") == 360


def test_phone_shows_objects_first_and_keeps_filters_at_hand(site, page):
    page.set_viewport_size({"width": 360, "height": 740})
    page.goto(site)
    rows = page.locator("#catalogBody tr")
    sync_api.expect(rows.nth(2)).to_be_in_viewport(ratio=1)
    # A long status used to cover the title.
    covered = rows.evaluate_all(
        """rows => rows.filter(r => {
            const title = r.querySelector('.col-title').getBoundingClientRect();
            const status = r.querySelector('.col-review').getBoundingClientRect();
            return status.top < title.bottom - 1 && status.left < title.right;
        }).length"""
    )
    assert covered == 0
    page.click("#filterToggle")
    page.select_option("#filterCollection", "werke")
    page.click("#filterToggle")
    sync_api.expect(page.locator("#filterCollection")).to_be_hidden()
    sync_api.expect(page.locator("#activeFilters")).to_contain_text("Werke")


def test_navigation_marks_the_place_and_keeps_the_filter(site, page):
    page.goto(site + "#catalog?collection=werke")
    page.click("nav [data-view=about]")
    sync_api.expect(page.locator("nav [aria-current=page]")).to_have_text("About")
    page.click("nav [data-view=catalog]")
    sync_api.expect(page.locator("nav [aria-current=page]")).to_have_text("Katalog")
    sync_api.expect(page.locator("#activeFilters")).to_contain_text("Werke")


def test_paging_lists_every_object_once(site, page):
    page.goto(site + "#catalog?reason=language_mismatch&sort=pid")
    sync_api.expect(page.locator("#catalogBody tr").first).to_be_visible()
    first, listed = _listed(page), []
    while True:
        listed += _listed(page)
        if page.locator("#nextPage").is_disabled():
            break
        page.click("#nextPage")
    assert len(listed) > len(first)
    assert listed == page.evaluate("state.filteredObjects.map(o => o.id)")
    while page.locator("#prevPage").is_enabled():
        page.click("#prevPage")
    assert _listed(page) == first


def test_arrow_keys_turn_the_page(site, page):
    page.goto(site + VALID)
    _shown_page(page, "1 / 8")
    page.keyboard.press("ArrowRight")
    _shown_page(page, "2 / 8")
    page.keyboard.press("ArrowLeft")
    _shown_page(page, "1 / 8")


def test_reading_view_shows_gaps_and_angle_brackets(review):
    _change_elsewhere(6, "vor <b>fett</b> [...] nach")
    review.show(CHART, 5)
    text = review.page.locator("#transcription")
    sync_api.expect(text).to_have_text("vor <b>fett</b> […] nach")
    sync_api.expect(text.locator(".tm-gap")).to_have_text("[…]")


def test_marginalia_button_keeps_the_text_of_the_page(review):
    page = review.page
    before = _stored(review)[5].rstrip()
    review.show(CHART, 5)
    page.click("#editBtn")
    page.click("[data-markup=marginalie]")
    page.keyboard.insert_text("Notiz")
    with page.expect_response("**/api/edit"):
        page.click("#editSaveBtn")
    assert before and _stored(review)[5] == f"{before}\n\n[Marginalie: Notiz]"


def test_stamp_button_gives_the_stamp_a_line_of_its_own(review):
    page = review.page
    _change_elsewhere(6, "Erste Zeile\nZweite Zeile")
    review.show(CHART, 5)
    page.click("#editBtn")
    page.locator("#textPanel textarea").evaluate("field => field.setSelectionRange(3, 3)")
    page.click("[data-markup=stempel]")
    page.keyboard.insert_text("WIEN 1912")
    with page.expect_response("**/api/edit"):
        page.click("#editSaveBtn")
    assert _stored(review)[5] == "Erste Zeile\n[Stempel: WIEN 1912]\nZweite Zeile"


def test_reading_view_shows_the_forms_of_the_guidelines(review):
    # Transposition as in o:szd.2759, page 1
    _change_elsewhere(6, "[Abbildung]\nUnterschrift, {alles und das Wichtigste,} die\n~~alles und das Wichtigste~~ beinahe\n\n[Marginalie:] alt")
    review.show(CHART, 5)
    text = review.page.locator("#transcription")
    sync_api.expect(text.locator(".tm-note")).to_have_text(["[Abbildung]", "alt"])
    sync_api.expect(text.locator("ins")).to_have_text("alles und das Wichtigste,")
    sync_api.expect(text.locator("del")).to_have_text("alles und das Wichtigste")


def test_comparison_shows_the_texts_of_its_page(site, page, site_docs):
    objects = read_json(site_docs / "data" / "korrespondenzen.json")["objects"]
    texts = next(o for o in objects if o["id"] == AGENT)["consensus"]["pages"]
    for number in (1, 2):
        page.goto(site + f"#view/{AGENT}/{number}")
        _shown_page(page, f"{number} /")
        if not page.locator("#diffPanel").is_visible():
            page.click("#diffBtn")
        columns = page.locator("#diffContent .diff__column")
        for column, key in ((0, "transcription_a"), (1, "transcription_b")):
            sync_api.expect(columns.nth(column)).to_contain_text(" ".join(texts[number - 1][key].split("\n")[0].split()))


def test_show_through_is_a_note_and_ends_when_the_page_is_emptied(site, page):
    page.goto(site + "#catalog?note=show_through")
    sync_api.expect(page.locator("#catalogBody tr").first).to_be_visible()
    assert page.evaluate("state.filteredObjects.every(o => o.showThroughPages.length)")
    key = page.evaluate("state.filteredObjects.find(o => o.pid === 'o:szd.2225').id")
    page.goto(site + "#view/o_szd.2225/4")
    context = page.locator("#viewerContext")
    sync_api.expect(context).to_contain_text("Durchscheinende Schrift, Seite 4")
    page.evaluate("""key => {
        const pages = getViewerObject(key).pages;
        pages[3].transcription = '';
        showStoredState(key);
    }""", key)
    sync_api.expect(context).not_to_contain_text("Durchscheinende Schrift")


def test_brackets_to_check_are_a_note_and_end_with_the_correction(site, page):
    page.goto(site + "#catalog?note=brackets")
    sync_api.expect(page.locator("#catalogBody tr").first).to_be_visible()
    assert page.evaluate("state.filteredObjects.every(o => o.bracketPages.length)")
    page.goto(site + f"#view/o_szd.2286{SUFFIX}/1")
    context = page.locator("#viewerContext")
    sync_api.expect(context).to_contain_text("Klammern prüfen, Seite")
    # The pattern gives the same pages in Python and in JavaScript.
    assert page.evaluate("""() => {
        const o = state.filteredObjects.length && getViewerObject(state.catalog.find(c => c.pid === 'o:szd.2286').id);
        return JSON.stringify(bracketPages(o)) === JSON.stringify(state.catalog.find(c => c.pid === 'o:szd.2286').bracketPages);
    }""")
    page.evaluate("""() => {
        const id = state.catalog.find(c => c.pid === 'o:szd.2286').id;
        getViewerObject(id).pages.forEach(p => { p.transcription = p.transcription.replace(/\\[[^\\]]*\\]/g, ''); });
        showStoredState(id);
    }""")
    sync_api.expect(context).not_to_contain_text("Klammern prüfen")


def test_duplicates_are_marked_and_named_beside_the_total(site, page):
    page.goto(site + "#catalog")
    sync_api.expect(page.locator("#resultCount")).to_contain_text("darunter 5 Dubletten")
    page.goto(site + "#catalog?note=duplicate")
    sync_api.expect(page.locator("#catalogBody tr")).to_have_count(5)
    page.goto(site + f"#view/o_szd.99001{SUFFIX}/1")
    sync_api.expect(page.locator("#viewerContext")).to_contain_text("Dublette von o:szd.3020")
