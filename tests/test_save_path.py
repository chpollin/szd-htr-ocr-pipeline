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
from result_files import read_json, revision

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

    seen = revision(read_json(folder / NAME))

    def post(text: str, page: dict | None = None, **headers: str) -> tuple[int, dict]:
        body = {
            "object_id": OBJECT_ID,
            "collection": COLLECTION,
            "expected_revision": seen,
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
    apply = serve._apply_texts

    def slow(*args):
        time.sleep(0.4)
        return apply(*args)

    monkeypatch.setattr(serve, "_apply_texts", slow)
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
    name = f"results/{COLLECTION}/{NAME}.1234.tmp"
    ignored = subprocess.run(["git", "check-ignore", "-q", name], cwd=repo_root, check=False)
    assert ignored.returncode == 0


def test_text_that_breaks_the_write_leaves_the_old_file(server):
    """Half of a surrogate pair cannot be encoded, so the write breaks off after
    the file was opened."""
    before = server.path.read_bytes()
    status, answer = server.post("halbes Zeichen \ud83d")
    assert server.path.read_bytes() == before
    assert status == 500
    assert "Schreibfehler" in answer["error"]
    assert [p.name for p in server.path.parent.iterdir() if p.suffix != ".bak"] == [NAME]


def test_failed_replacement_leaves_the_old_file(server, monkeypatch):
    def locked(*args, **kwargs):
        raise PermissionError("file is open elsewhere")

    monkeypatch.setattr(os, "replace", locked)
    before = server.path.read_bytes()
    status, answer = server.post("abgebrochen")
    assert server.path.read_bytes() == before
    assert status == 500
    assert "Schreibfehler" in answer["error"]
    assert [p.name for p in server.path.parent.iterdir() if p.suffix != ".bak"] == [NAME]


def _raw(server, body: bytes, path: str = "/api/edit", **headers: str) -> tuple[int, dict]:
    connection = http.client.HTTPConnection("127.0.0.1", server.port, timeout=20)
    connection.putrequest("POST", path)
    sent = {"Content-Type": "application/json", "Content-Length": str(len(body))}
    sent.update({k.replace("_", "-"): v for k, v in headers.items()})
    for name, value in sent.items():
        connection.putheader(name, value)
    connection.endheaders()
    connection.send(body)
    response = connection.getresponse()
    answer = json.loads(response.read())
    connection.close()
    return response.status, answer


@pytest.mark.parametrize(
    "body, headers, status",
    [
        (b"", {}, 400),
        (b"[1]", {}, 400),
        (b'"text"', {}, 400),
        (b"\xff\xfe", {}, 400),
        (b"{}", {"Content_Length": "abc"}, 400),
        (b"{}", {"Content_Length": "-1"}, 400),
        (b"{}", {"Content_Length": "999999999999"}, 400),
        pytest.param(b'{"a":' + b"[" * 100_000, {}, 400, id="deeply nested"),
        (b'{"object_id": "\\ud800", "collection": "autographen"}', {}, 400),
        (b'{"object_id": 5, "collection": "autographen"}', {}, 400),
        (b'{"object_id": "o_szd.1", "collection": "autographen"}', {}, 404),
    ],
)
def test_malformed_request_is_answered(server, body, headers, status):
    """A dropped connection would look to the viewer like a stopped server."""
    assert _raw(server, body, **headers)[0] == status


def test_damaged_result_file_is_reported(server):
    server.path.write_text("{", encoding="utf-8")
    status, answer = server.post("Text")
    assert status == 500
    assert "Prüfserver" in answer["error"]


def test_no_request_reaches_a_file_outside_the_collection(server, tmp_path):
    outside = tmp_path / "victim.json"
    outside.write_text(json.dumps({"result": {"pages": [{"page": 1, "transcription": "a"}]}}))
    before = outside.read_bytes()
    for wrong in (
        {"object_id": "o_szd.3049", "model": "x/../../victim"},
        {"object_id": "../victim"},
        {"object_id": "o_szd.3049_x/../../victim"},
    ):
        body = {"collection": COLLECTION, "expected_revision": "x", **wrong}
        _raw(server, json.dumps(body).encode())
    assert outside.read_bytes() == before


def test_change_between_reading_and_writing_is_not_lost(server, monkeypatch):
    """A script or a second server writes without the lock of this process."""
    apply = serve._apply_texts
    foreign = json.loads(server.path.read_text(encoding="utf-8"))
    foreign["result"]["pages"][0]["transcription"] = "vom Skript"

    def meanwhile(*args):
        server.path.write_text(json.dumps(foreign), encoding="utf-8")
        return apply(*args)

    monkeypatch.setattr(serve, "_apply_texts", meanwhile)
    assert server.post("eigen")[0] == 409
    assert json.loads(server.path.read_text(encoding="utf-8")) == foreign


def test_states_follow_every_change(server):
    def states() -> dict:
        connection = http.client.HTTPConnection("127.0.0.1", server.port, timeout=20)
        connection.request("GET", "/api/states")
        answer = json.loads(connection.getresponse().read())
        connection.close()
        return answer["objects"]

    key = NAME.removesuffix(".json")
    assert key not in states()
    now = read_json(server.path)
    request = {"object_id": OBJECT_ID, "collection": COLLECTION, "status": "approved"}
    body = json.dumps({**request, "expected_revision": revision(now)}).encode()
    assert _raw(server, body, "/api/approve")[0] == 200
    assert states()[key]["review"]["status"] == "approved"


def test_second_server_on_the_same_port_is_refused(monkeypatch):
    first = serve.ReviewServer(("127.0.0.1", 0), serve.SZDHandler)
    try:
        monkeypatch.setattr("sys.argv", ["serve.py", "--port", str(first.server_port)])
        with pytest.raises(SystemExit, match="nicht frei"):
            serve.main()
    finally:
        first.server_close()
