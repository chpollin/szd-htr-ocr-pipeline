"""The viewer in a real browser, public and with the local review server.

docs/app.js and docs/app.css have no build step and no unit seam, and layout
faults show only on a rendered page. Playwright stays optional: without it, or
without an installed Chromium, these tests are skipped.
"""

import functools
import http.server
import json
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
    # Turning the page saves once more, so the second correction waits for that answer.
    with review.page.expect_response("**/api/edit") as response:
        review.page.click("#nextPageBtn")
    assert response.value.ok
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
        assert serve.handle_edit(
            {
                "object_id": "o_szd.3049",
                "collection": "autographen",
                "reviewed_by": "other",
                "pages": [{"page_position": 6, "transcription": text}],
            }
        ).get("ok")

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
