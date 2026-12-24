"""The write path of pipeline/serve.py over HTTP, on a copy of a real object.

A correction must not disappear when two windows save at once, when a write
breaks off, or when a page of another site sends a request to the local server.
"""

import http.client
import http.server
import json
import os
import shutil
import subprocess
import threading
import time
from types import SimpleNamespace

import pytest

import reviewer
import serve

COLLECTION = "autographen"
OBJECT_ID = "o_szd.3049"
NAME = f"{OBJECT_ID}_gemini-3.1-flash-lite-preview.json"


@pytest.fixture
def server(repo_root, tmp_path, monkeypatch):
    folder = tmp_path / COLLECTION
    folder.mkdir()
    shutil.copy(repo_root / "results" / COLLECTION / NAME, folder)
    monkeypatch.setattr(serve, "RESULTS_BASE", tmp_path)
    monkeypatch.setattr(reviewer, "_cached_default", "test-reviewer")
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), serve.SZDHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    port = httpd.server_port

    def post(text: str, page: dict | None = None, **headers: str) -> tuple[int, dict]:
        body = {
            "object_id": OBJECT_ID,
            "collection": COLLECTION,
            "expected_reviewed_at": None,
            "pages": [{"page_position": 6, **(page or {}), "transcription": text}],
        }
        sent = {"Content-Type": "application/json"}
        sent.update({k.replace("_", "-"): v for k, v in headers.items()})
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
        connection.request("POST", "/api/edit", json.dumps(body), sent)
        response = connection.getresponse()
        answer = json.loads(response.read())
        connection.close()
        return response.status, answer

    yield SimpleNamespace(post=post, path=folder / NAME, port=port)
    httpd.shutdown()
    httpd.server_close()


def _text(path, position: int = 6) -> str:
    result = json.loads(path.read_text(encoding="utf-8"))
    return result["result"]["pages"][position - 1]["transcription"]


def test_of_two_simultaneous_saves_one_is_refused(server, monkeypatch):
    """The delay lies between the conflict check and the write."""
    record = serve.record_reviewer

    def slow(*args):
        time.sleep(0.4)
        return record(*args)

    monkeypatch.setattr(serve, "record_reviewer", slow)
    answers = {}
    threads = [
        threading.Thread(target=lambda t=text: answers.update({t: server.post(t)[0]}))
        for text in ("Fenster eins", "Fenster zwei")
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(answers.values()) == [200, 409]
    assert answers[_text(server.path)] == 200


@pytest.mark.parametrize(
    "headers, status",
    [
        ({"Origin": "https://example.org"}, 403),
        ({"Origin": "null"}, 403),
        ({"Origin": "http://localhost:1"}, 403),
        ({"Origin": "http://127.0.0.1:{port}.example.org"}, 403),
        ({"Content_Type": "text/plain"}, 415),
        ({"Content_Type": "application/x-www-form-urlencoded"}, 415),
    ],
)
def test_post_from_elsewhere_is_refused(server, headers, status):
    before = server.path.read_bytes()
    headers = {k: v.replace("{port}", str(server.port)) for k, v in headers.items()}
    assert server.post("fremd", **headers)[0] == status
    assert server.path.read_bytes() == before


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Origin": "http://127.0.0.1:{port}"},
        {"Content_Type": "application/json; charset=utf-8"},
    ],
)
def test_post_of_the_viewer_or_a_script_is_accepted(server, headers):
    headers = {k: v.replace("{port}", str(server.port)) for k, v in headers.items()}
    assert server.post("eigen", **headers)[0] == 200
    assert _text(server.path) == "eigen"


def test_page_number_that_contradicts_the_position_is_refused(server):
    before = server.path.read_bytes()
    pages = json.loads(before)["result"]["pages"]
    status, answer = server.post("falsche Seite", {"page": pages[4]["page"]})
    assert status == 409
    assert "page_position" in answer["error"]
    assert server.path.read_bytes() == before
    assert server.post("richtige Seite", {"page": pages[5]["page"]})[0] == 200


def test_viewer_cannot_be_embedded_in_another_page(server):
    """An embedded viewer would send clicks with the own Origin."""
    connection = http.client.HTTPConnection("127.0.0.1", server.port, timeout=20)
    for path in ("/index.html", "/api/status"):
        connection.request("GET", path)
        response = connection.getresponse()
        response.read()
        assert response.getheader("X-Frame-Options") == "DENY"
        assert response.getheader("Content-Security-Policy") == "frame-ancestors 'none'"
    connection.close()


def test_left_over_temporary_files_stay_out_of_git(repo_root):
    name = f"results/{COLLECTION}/{NAME}.tmp"
    ignored = subprocess.run(["git", "check-ignore", "-q", name], cwd=repo_root, check=False)
    assert ignored.returncode == 0


def test_text_that_breaks_the_write_leaves_the_old_file(server):
    """Half of a surrogate pair cannot be encoded, so the write breaks off after
    the file was opened."""
    before = server.path.read_bytes()
    status, answer = server.post("halbes Zeichen \ud83d")
    assert server.path.read_bytes() == before
    assert status == 400
    assert "Schreibfehler" in answer["error"]
    assert [p.name for p in server.path.parent.iterdir() if p.suffix != ".bak"] == [NAME]


def test_failed_replacement_leaves_the_old_file(server, monkeypatch):
    def locked(*args, **kwargs):
        raise PermissionError("file is open elsewhere")

    monkeypatch.setattr(os, "replace", locked)
    before = server.path.read_bytes()
    status, answer = server.post("abgebrochen")
    assert server.path.read_bytes() == before
    assert status == 400
    assert "Schreibfehler" in answer["error"]
    assert [p.name for p in server.path.parent.iterdir() if p.suffix != ".bak"] == [NAME]
