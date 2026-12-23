"""The public viewer in a real browser.

docs/app.js and docs/app.css have no build step and no unit seam, and layout
faults show only on a rendered page. Playwright stays optional: without it, or
without an installed Chromium, these tests are skipped.
"""

import functools
import http.server
import threading

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

SUFFIX = "_gemini-3.1-flash-lite-preview"
VALID = f"#view/o_szd.701{SUFFIX}/1"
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
    page.goto(site + "#catalog?search=99001")
    page.fill("#searchInput", "99001")
    sync_api.expect(page.locator("#catalogBody")).to_contain_text("99001")
    page.wait_for_timeout(500)
    assert [url for url in asked if "/local-image/" in url] == []
