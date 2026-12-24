"""The viewer in a real browser, public and with the local review server.

docs/app.js and docs/app.css have no build step and no unit seam, and layout
faults show only on a rendered page. Playwright stays optional: without it, or
without an installed Chromium, these tests are skipped.
"""

import functools
import http.server
import json
import re
import shutil
import threading
from types import SimpleNamespace

import pytest

import build_viewer_data
import reviewer
import serve

sync_api = pytest.importorskip("playwright.sync_api")

SUFFIX = "_gemini-3.1-flash-lite-preview"
VALID = f"#view/o_szd.701{SUFFIX}/1"
CHART = f"o_szd.3049{SUFFIX}"
DUPLICATE = f"o_szd.351{SUFFIX}"
UNRECORDED = f"o_szd.137{SUFFIX}"
PHONE = {"width": 390, "height": 844}


@pytest.fixture(scope="module")
def site(repo_root):
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler, directory=str(repo_root / "docs")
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


def test_status_chart_counts_every_object_once(site, page):
    page.goto(site + "#stats")
    page.wait_for_selector("#chartReview")
    parts, total, priority = page.evaluate(
        """() => {
            const chart = Chart.getChart('chartReview').data;
            const first = chart.labels.findIndex(l => l.startsWith('Ungeprüft, zuerst sichten'));
            return [chart.datasets[0].data.reduce((a, b) => a + b, 0),
                state.catalog.length, chart.datasets[0].data[first]];
        }"""
    )
    assert parts == total
    page.goto(site + "#catalog?review_status=priority")
    sync_api.expect(page.locator("#resultCount")).to_contain_text(f"{priority} von")


def test_unknown_object_address_leaves_a_usable_viewer(site, page):
    page.goto(site + VALID)
    sync_api.expect(page.locator("#viewerMeta")).to_contain_text("Reichner")
    page.goto(site + "#view/nonexistent/1")
    viewer = page.locator("#viewer")
    sync_api.expect(viewer).to_contain_text("Objekt nicht gefunden")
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
    result = json.loads(
        (repo_root / f"results/autographen/{CHART}.json").read_text(encoding="utf-8")
    )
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


def test_only_approvals_with_a_recorded_reviewer_count_as_human_checked(site, page, repo_root):
    catalog = json.loads((repo_root / "docs/catalog.json").read_text(encoding="utf-8"))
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
    """The review server on a temporary copy of three real objects."""
    results, docs = tmp_path / "results", tmp_path / "docs"
    for folder, name in (
        ("werke", DUPLICATE),
        ("autographen", CHART),
        ("lebensdokumente", UNRECORDED),
    ):
        (results / folder).mkdir(parents=True)
        shutil.copy(repo_root / "results" / folder / f"{name}.json", results / folder)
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
    page = context.new_page()
    page.goto(f"http://127.0.0.1:{server.server_port}/")
    # The name comes from the server; before it is there, saving opens a prompt.
    sync_api.expect(page.locator("#workspaceReviewer")).to_contain_text("test-reviewer")

    def show(name: str, viewer_page: int) -> None:
        page.goto(f"http://127.0.0.1:{server.server_port}/#view/{name}/{viewer_page}")
        sync_api.expect(page.locator("#pageInfo")).to_contain_text(f"{viewer_page} /")

    def load(name: str) -> dict:
        return json.loads(next(results.glob(f"*/{name}.json")).read_text(encoding="utf-8"))

    yield SimpleNamespace(page=page, results=results, show=show, load=load)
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
    assert result["review"]["reviewed_by"] == "test-reviewer"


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
    """Another user or a script changes the file of CHART without this window."""
    assert serve.handle_edit(
        {
            "object_id": "o_szd.3049",
            "collection": "autographen",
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
    assert review.load(CHART)["review"]["reviewed_by"] == "other"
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
    sync_api.expect(page.locator("#toast")).to_contain_text("nicht erreichbar")
    page.unroute("**/api/edit")
    page.click(button)
    sync_api.expect(page.locator("#toast")).to_contain_text(
        re.compile("Nicht freigegeben|markiert|Verified")
    )
    assert _stored(review)[5] == "fremde Fassung"
    assert review.load(CHART)["review"]["reviewed_by"] == "other"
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
    assert review.load(CHART)["review"]["reviewed_by"] == "other"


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
    assert review.load(CHART)["review"]["reviewed_by"] == "other"
    page.click(button)
    page.wait_for_timeout(300)
    assert review.load(CHART)["review"]["reviewed_by"] == "other"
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
    sync_api.expect(page.locator("#transcription")).to_contain_text("Fehler beim Laden")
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
    page.click("#editBtn", timeout=5000)


def test_text_stored_by_another_window_causes_no_warning(review):
    """Both windows have loaded the same unsaved text."""
    first, dialogs = review.page, []
    entry = [f"{CHART}:4", {"transcription": "offen", "base": None}]
    first.evaluate("e => localStorage.setItem('szd-htr-edits', JSON.stringify([e]))", entry)
    first.reload()
    review.show(CHART, 5)
    second = first.context.new_page()
    second.on("dialog", lambda dialog: (dialogs.append(dialog.type), dialog.accept()))
    second.goto(first.url)
    for window in (first, second):
        sync_api.expect(window.locator("#transcription")).to_have_text("offen")
        window.click("#editBtn")
    with first.expect_response("**/api/edit") as response:
        first.click("#editSaveBtn")
    assert response.value.ok
    sync_api.expect(first.locator("#toast")).to_contain_text("Gespeichert")
    second.locator("#transcriptionEdit").press("End")
    second.reload()
    assert dialogs == []

    # A window that still holds the text learns on saving that it is stored.
    first.evaluate("e => localStorage.setItem('szd-htr-edits', JSON.stringify([e]))", entry)
    second.route("**/api/object*", lambda route: route.abort())
    second.reload()
    sync_api.expect(second.locator("#transcription")).to_have_text("offen")
    second.unroute("**/api/object*")
    second.click("#editBtn")
    with second.expect_response("**/api/edit") as response:
        second.click("#editSaveBtn")
    assert response.value.status == 409
    sync_api.expect(second.locator("#toast")).to_contain_text("bereits gespeichert")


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
    assert review.load(CHART)["review"]["reviewed_by"] == "other"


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
