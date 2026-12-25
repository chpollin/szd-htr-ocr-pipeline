"""Local review server: serves the viewer in docs/ and stores corrections and approvals.

Every change goes straight into the result file under results/, one request at
a time and in one step, so a write that breaks off leaves the old file.

Usage:
  python pipeline/serve.py              # http://localhost:8000
  python pipeline/serve.py --port 5501
  python pipeline/serve.py --rebuild    # renew the viewer data first

Endpoints:
  GET  /api/status      server name and suggested reviewer
  GET  /api/object      current text, review block and queries of one object
  GET  /api/states      review block and open queries of all objects
  GET  /api/git-status  uncommitted changes under results/
  POST /api/edit        store corrected texts; never sets a status
  POST /api/approve     set approved, gt_verified or agent_verified, or withdraw
  POST /api/consult     raise or settle a query to an expert

Every POST needs `Content-Type: application/json` and, if the client sends an
Origin, the address of this server; otherwise any open web page could change
results. /api/edit and /api/approve also need `expected_revision` from
/api/object, so that nobody overwrites or approves a state they have not seen.

Body of every POST: `object_id` ("o_szd.161"), `collection`, `reviewed_by`. Further
  edit     `pages`, a list of {`page_position` (1-based) or `page`, `transcription`}
  approve  `status` (approved, gt_verified, agent_verified, withdrawn), optionally
           `pages` as above; agent_verified needs `agent_model` and takes
           `errors_found` and `estimated_accuracy`
  consult  `page_position` and `note`, or `resolve` (`requested_at` of the query)
           and `answer`

Attribution: the viewer sends `reviewed_by`. Empty means that nobody gave a name. Without it the name comes from
reviewer.default_reviewer() (SZD_REVIEWER, then git config user.name).
"""

import argparse
import json
import math
import os
import re
import socket
import subprocess
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

# Pipeline imports
sys.path.insert(0, str(Path(__file__).parent))
from config import BACKUP_ROOT, COLLECTIONS, RESULTS_BASE
from result_files import (
    HUMAN_STATUSES, FileChangedError, find_result_file, list_result_files, mark_corrected,
    open_queries, read_json, revision, write_json, text_fingerprint,
)
from reviewer import UNKNOWN_REVIEWER, clean_reviewer, default_reviewer, normalize, record_reviewer

DOCS_DIR = Path(__file__).parent.parent / "docs"
_VALID_OBJECT_ID = re.compile(r"^o_szd\.[0-9a-zA-Z._-]+$")
_VALID_COLLECTION = frozenset(COLLECTIONS.keys())
MAX_NOTE = 2000
MAX_BODY = 20_000_000  # bytes; the largest object has far less text
# Lokale Faksimile-Auslieferung: /local-image/<collection>/<object_id>/IMG_<n>.jpg
_LOCAL_IMAGE_RE = re.compile(
    r"^/local-image/([a-z]+)/(o_szd\.[0-9a-zA-Z._-]+)/(IMG_\d+\.(?:jpg|jpeg))$"
)

# Held from reading a result file to replacing it, so that of two saves based on
# the same state the second sees the first and is refused. GET /api/object takes
# it too: Windows refuses to replace a file that is open for reading.
_RESULTS_LOCK = threading.Lock()


def _validate_ids(object_id: str, collection: str) -> str | None:
    """Return error message if IDs are invalid, None if OK."""
    if not _VALID_OBJECT_ID.match(object_id):
        return f"Ungültige object_id: {object_id}"
    if collection not in _VALID_COLLECTION:
        return f"Ungültige collection: {collection}"
    return None


def _load(data: dict) -> tuple[Path, bytes, dict] | dict:
    """Find and read the result file a request names, or return an error payload."""
    object_id, collection = data.get("object_id"), data.get("collection")
    if not isinstance(object_id, str) or not isinstance(collection, str) or not object_id or not collection:
        return {"error": "object_id und collection sind Pflichtfelder."}
    if err := _validate_ids(object_id, collection):
        return {"error": err}
    path = find_result_file(RESULTS_BASE / collection, object_id)
    if not path:
        return {"error": f"Ergebnis-Datei nicht gefunden: {object_id} in {collection}", "status_code": 404}
    raw = path.read_bytes()
    return path, raw, json.loads(raw.decode("utf-8"))


def _load_for_change(data: dict) -> tuple[Path, bytes, dict] | dict:
    """As _load(), and refuse a request that does not start from the current state."""
    loaded = _load(data)
    if isinstance(loaded, dict):
        return loaded
    result = loaded[2]
    if not (result.get("result") or {}).get("pages"):
        return {
            "error": "Objekt hat keine transkribierten Seiten und kann nicht bearbeitet oder freigegeben werden.",
            "status_code": 400,
        }
    expected = data.get("expected_revision")
    if not isinstance(expected, str) or not expected:
        return {"error": "expected_revision fehlt. Bitte die Seite neu laden.", "status_code": 428}
    if expected != revision(result):
        return dict(_CONFLICT)
    return loaded


_CONFLICT = {
    "error": "Objekt wurde inzwischen geändert, bitte neu laden.",
    "conflict": True,
    "status_code": 409,
}


def _store(path: Path, raw: bytes, result: dict) -> dict:
    """Write a changed result and return the state the viewer goes on with."""
    try:
        write_json(path, result, backup=True, unless_changed_from=raw)
    except FileChangedError:
        return dict(_CONFLICT)
    except (OSError, ValueError) as e:  # ValueError covers text that cannot be encoded
        return {"error": f"Schreibfehler: {e}", "status_code": 500}
    return {"ok": True, "file": path.name, **_state(result)}


def _state(result: dict) -> dict:
    return {
        "revision": revision(result),
        "review": result.get("review"),
        "consult": result.get("consult") or [],
    }


def resolve_target_page(
    export_page: dict, result_pages: list[dict]
) -> tuple[dict | None, dict | None]:
    """Resolve an edit payload entry to its page dict in result_pages.

    Prefers 1-based page_position (knowledge/data.md §9). Falls back to page
    number only when unique in result_pages; returns an error dict on invalid
    page_position (400), on a page number that contradicts it (409) or on an
    ambiguous page number (409).
    """
    page_pos = export_page.get("page_position")
    if page_pos is not None:
        if (
            isinstance(page_pos, bool)
            or not isinstance(page_pos, int)
            or not (1 <= page_pos <= len(result_pages))
        ):
            return None, {
                "error": f"Ungültige page_position: {page_pos} (erlaubt: 1..{len(result_pages)})",
                "status_code": 400,
            }
        target = result_pages[page_pos - 1]
        page_num, stored_num = export_page.get("page"), target.get("page")
        if page_num is not None and stored_num is not None and page_num != stored_num:
            return None, {
                "error": (
                    f"Seitennummer {page_num} widerspricht page_position {page_pos} "
                    f"(dort steht Seite {stored_num})."
                ),
                "status_code": 409,
            }
        return target, None

    page_num = export_page.get("page")
    if page_num is None:
        return None, {
            "error": "Seite ohne page_position und ohne page-Nummer.",
            "status_code": 400,
        }
    matches = [rp for rp in result_pages if rp.get("page") == page_num]
    if len(matches) > 1:
        return None, {
            "error": (
                f"Mehrdeutige Seitennummer {page_num} ({len(matches)} Treffer); "
                "page_position erforderlich."
            ),
            "status_code": 409,
        }
    if not matches:
        return None, None
    return matches[0], None


def read_object(object_id: str, collection: str) -> dict:
    """Current page texts, review block and queries of one object.

    The files in docs/data are as old as their last build, so the viewer would
    otherwise answer for a state that a correction has already replaced.
    """
    loaded = _load({"object_id": object_id, "collection": collection})
    if isinstance(loaded, dict):
        return loaded
    result = loaded[2]
    return {
        **_state(result),
        "pages": [
            {
                "transcription": p.get("transcription", ""),
                "notes": p.get("notes", ""),
                "type": p.get("type"),
            }
            for p in (result.get("result") or {}).get("pages") or []
        ],
    }


_states_cache: dict[Path, tuple[tuple[int, int], dict | None]] = {}


def read_states() -> dict:
    """Review block and open queries of every object that has either.

    The catalogue is as old as its last build. Files are read in parallel and
    again only after a change, because a first pass over all of them is slow.
    """
    def state(path: Path) -> tuple[str, dict | None]:
        stat = path.stat()
        stamp = (stat.st_mtime_ns, stat.st_size)
        cached = _states_cache.get(path)
        if not cached or cached[0] != stamp:
            result = read_json(path)
            entry = {"review": result.get("review"), "openConsult": open_queries(result)}
            cached = (stamp, entry if entry["review"] or entry["openConsult"] else None)
            _states_cache[path] = cached
        return path.stem, cached[1]

    paths = [p for c in COLLECTIONS if (RESULTS_BASE / c).is_dir() for p in list_result_files(RESULTS_BASE / c)]
    with ThreadPoolExecutor(16) as pool:
        return {"ok": True, "objects": {name: s for name, s in pool.map(state, paths) if s}}


def _apply_texts(pages: object, result: dict, reviewer: str, now: str) -> list[int] | dict:
    """Write the sent texts into result and return the numbers of the changed pages.

    Every entry is checked before the first one is applied, so an invalid one
    leaves the object untouched. The error payload is returned instead.
    """
    result_pages = result["result"]["pages"]
    if not isinstance(pages, list) or not pages:
        return {"error": "pages muss eine Liste mit mindestens einer Seite sein.", "status_code": 400}
    resolved: list[tuple[dict, dict]] = []
    for sent in pages:
        if not isinstance(sent, dict) or not isinstance(sent.get("transcription"), str):
            return {"error": "Jede Seite braucht ein Textfeld transcription.", "status_code": 400}
        if unknown := set(sent) - {"page", "page_position", "transcription"}:
            return {"error": f"Unbekannte Felder einer Seite: {', '.join(sorted(unknown))}", "status_code": 400}
        target, err = resolve_target_page(sent, result_pages)
        if err:
            return err
        if target is None:
            return {"error": f"Seite {sent.get('page')} gibt es in diesem Objekt nicht.", "status_code": 400}
        resolved.append((sent, target))

    changed = []
    for sent, target in resolved:
        old, new = target.get("transcription") or "", sent["transcription"]
        if old == new:
            continue
        # The machine text is kept once, on the first correction, and never replaced.
        target.setdefault("transcription_llm", old)
        target.setdefault("edit_history", []).append({
            "original_transcription": old,
            "edited_by": reviewer,
            "edited_at": now,
            "source": "human",
        })
        target["transcription"] = new
        number = target.get("page")
        changed.append(number if number is not None else result_pages.index(target) + 1)
    return changed


def _merge_edited_pages(review: dict, changed: list[int]) -> None:
    review["edited_pages"] = sorted({*(review.get("edited_pages") or []), *changed})


def handle_edit(data: dict) -> dict:
    """Store corrected page texts. A correction never approves an object.

    An object without a review block stays unchecked; for the others see
    mark_corrected().
    """
    loaded = _load_for_change(data)
    if isinstance(loaded, dict):
        return loaded
    path, raw, result = loaded
    if "status" in data:
        return {"error": "Eine Korrektur setzt keinen Status. Freigegeben wird über /api/approve.", "status_code": 400}

    now = _now()
    reviewer = clean_reviewer(data.get("reviewed_by"))
    changed = _apply_texts(data.get("pages"), result, reviewer, now)
    if isinstance(changed, dict):
        return changed
    if not changed:
        return {"ok": True, "file": path.name, **_state(result)}

    if review := result.get("review"):
        mark_corrected(review, changed, now)

    answer = _store(path, raw, result)
    if answer.get("ok"):
        print(f"  EDIT: {path.name} -- {len(changed)} Seite(n) (by {reviewer})")
    return answer


def handle_approve(data: dict) -> dict:
    """Set the review status, together with the texts still unsaved in the viewer.

    Both go into one write, so an approval never stands beside a text it does
    not cover.
    """
    status = data.get("status")
    if status not in ("approved", "agent_verified", "gt_verified", "withdrawn"):
        return {"error": f"Ungültiger Status: {status}", "status_code": 400}
    loaded = _load_for_change(data)
    if isinstance(loaded, dict):
        return loaded
    path, raw, result = loaded

    now = _now()
    reviewer = clean_reviewer(data.get("reviewed_by"))
    changed = []
    if status in HUMAN_STATUSES and data.get("reviewed_by") is not None and not normalize(data["reviewed_by"]):
        return {"error": "Eine Freigabe braucht einen Namen.", "status_code": 400}
    if data.get("pages") not in (None, []):
        if status == "agent_verified":
            return {"error": "Eine Agent-Prüfung speichert keine menschlichen Korrekturen.", "status_code": 400}
        changed = _apply_texts(data["pages"], result, reviewer, now)
        if isinstance(changed, dict):
            return changed

    review = dict(result.get("review") or {})
    if status == "withdrawn":
        return _withdraw(path, raw, result, reviewer)
    if status == "agent_verified" and review.get("status") in HUMAN_STATUSES:
        return {"error": "Eine menschliche Freigabe wird nicht durch eine Agent-Prüfung ersetzt.", "status_code": 409}
    corrected = [
        p["page"] for p in result["result"]["pages"]
        if p.get("page") is not None and p.get("edit_history")
    ]
    _merge_edited_pages(review, [*corrected, *changed])
    if review.get("status") == "agent_verified" and status in HUMAN_STATUSES:
        review["before_approval"] = dict(result["review"])
    review.update(status=status, reviewed_by=reviewer, reviewed_at=now, text_fingerprint=text_fingerprint(result))
    review.pop("corrected_at", None)
    review.pop("previous_status", None)
    record_reviewer(review, data.get("reviewed_by"))
    if status == "agent_verified":
        if not isinstance(data.get("agent_model"), str) or not data["agent_model"]:
            return {"error": "agent_model fehlt.", "status_code": 400}
        review["agent_model"] = data["agent_model"]
        for key in ("errors_found", "estimated_accuracy"):
            if key in data:
                value = data[key]
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                    return {"error": f"{key} muss eine Zahl sein.", "status_code": 400}
                review[key] = value
    result["review"] = review

    answer = _store(path, raw, result)
    if answer.get("ok"):
        print(f"  {status.upper()}: {path.name} (by {reviewer})")
    return answer


def _withdraw(path: Path, raw: bytes, result: dict, reviewer: str) -> dict:
    """Take back a human approval. An agent check that preceded it applies again."""
    review = result.get("review") or {}
    if review.get("status") not in HUMAN_STATUSES:
        return {"error": "Dieses Objekt hat keine menschliche Freigabe.", "status_code": 400}
    if "before_approval" in review:
        restored = result["review"] = review["before_approval"]
        # Corrections made since then are not covered by the agent check either.
        since = {
            p.get("page") or i: max(times)
            for i, p in enumerate(result["result"]["pages"], 1)
            if (times := [
                e["edited_at"] for e in p.get("edit_history") or []
                if e.get("edited_at", "") > (restored.get("reviewed_at") or "")
            ])
        }
        if since:
            mark_corrected(restored, list(since), max(since.values()))
    else:
        del result["review"]
    answer = _store(path, raw, result)
    if answer.get("ok"):
        print(f"  WITHDRAWN: {path.name} (by {reviewer})")
    return answer


def handle_consult(data: dict) -> dict:
    """Raise a query on a page for someone who knows the hand, or settle one.

    Queries stand beside the review block, because the rest of the object can be
    checked and approved while one passage is open. A settled query stays in the
    file, so the origin of a reading remains traceable.
    """
    loaded = _load(data)
    if isinstance(loaded, dict):
        return loaded
    path, raw, result = loaded
    pages = (result.get("result") or {}).get("pages") or []
    queries = result.setdefault("consult", [])
    now = _now()
    reviewer = clean_reviewer(data.get("reviewed_by"))

    if resolve := data.get("resolve"):
        query = next((q for q in queries if q.get("requested_at") == resolve), None)
        if query is None:
            return {"error": "Diese Rückfrage gibt es nicht.", "status_code": 404}
        if query.get("resolved_at"):
            return {"error": "Diese Rückfrage ist bereits erledigt.", "status_code": 409, **_state(result)}
        answer_text = data.get("answer")
        if not isinstance(answer_text, str) or not answer_text.strip():
            return {"error": "Zum Erledigen gehört eine kurze Antwort.", "status_code": 400}
        query.update(answer=answer_text.strip()[:MAX_NOTE], resolved_by=reviewer, resolved_at=now)
    else:
        position, note = data.get("page_position"), data.get("note")
        if isinstance(position, bool) or not isinstance(position, int) or not 1 <= position <= len(pages):
            return {"error": f"Ungültige page_position: {position}", "status_code": 400}
        if not isinstance(note, str) or not note.strip():
            return {"error": "Eine Rückfrage braucht eine Notiz zur Stelle.", "status_code": 400}
        # Sent again after an answer that got lost.
        if any(q["page_position"] == position and q["note"] == note.strip()[:MAX_NOTE]
               and not q.get("resolved_at") for q in queries):
            return {"ok": True, "file": path.name, **_state(result)}
        queries.append({
            "page_position": position,
            "note": note.strip()[:MAX_NOTE],
            "requested_by": reviewer,
            "requested_at": now,
        })

    answer = _store(path, raw, result)
    if answer.get("ok"):
        print(f"  CONSULT: {path.name}, {open_queries(result)} offen (by {reviewer})")
    return answer


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def git_status_results() -> dict:
    """Return the count and first filenames of uncommitted changes under results/."""
    repo_root = Path(__file__).parent.parent
    try:
        proc = subprocess.run(
            ["git", "status", "--porcelain", "results/"],
            cwd=str(repo_root), capture_output=True, encoding="utf-8", errors="replace", timeout=10,
        )
        if proc.returncode != 0:
            return {"error": proc.stderr.strip() or "git status failed"}
        lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        # Porcelain format: "XY <path>", e.g. " M results/werke/xyz.json"
        files = []
        for ln in lines[:10]:
            path = ln[3:] if len(ln) > 3 else ln
            files.append(path)
        return {
            "ok": True,
            "modified": len(lines),
            "files": files,
            "truncated": len(lines) > 10,
        }
    except FileNotFoundError:
        return {"error": "git not found in PATH"}
    except subprocess.TimeoutExpired:
        return {"error": "git status timed out"}
    except Exception as e:
        return {"error": str(e)}


_ALLOWED_HOSTS = {"localhost", "127.0.0.1"}


class SZDHandler(SimpleHTTPRequestHandler):
    """HTTP handler that serves docs/ and handles API requests."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DOCS_DIR), **kwargs)

    def end_headers(self):
        # An embedded viewer would send clicks with the own Origin.
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "frame-ancestors 'none'")
        super().end_headers()

    def _check_host(self) -> bool:
        """Reject requests with unexpected Host header (DNS rebinding protection)."""
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in _ALLOWED_HOSTS:
            self.send_error(403, "Forbidden: invalid Host header")
            return False
        return True

    def do_HEAD(self):
        if self._check_host():
            super().do_HEAD()

    def do_GET(self):
        if not self._check_host():
            return
        if self.path == "/api/status":
            # `reviewer` ist ein Vorschlag: das Frontend uebernimmt ihn nur,
            # wenn im Browser noch kein Name gesetzt ist.
            self._json_response({
                "local": True,
                "server": "szd-htr-serve",
                "reviewer": default_reviewer(),
            })
        elif self.path.startswith("/api/object?"):
            query = dict(parse_qsl(urlsplit(self.path).query))
            self._answer(lambda: read_object(query.get("object_id", ""), query.get("collection", "")))
        elif self.path == "/api/states":
            self._answer(read_states)
        elif self.path == "/api/git-status":
            self._json_response(git_status_results())
        elif self.path.startswith("/local-image/"):
            self._serve_local_image()
        else:
            super().do_GET()

    def _serve_local_image(self):
        """Liefert ein Faksimile aus BACKUP_ROOT fuer noch nicht ingestierte Platzhalter.

        Pfad: /local-image/<collection>/<object_id>/IMG_<n>.jpg
        -> BACKUP_ROOT/<subdir>/<object_id>/images/IMG_<n>.jpg
        Nur lokal nutzbar; auf anderen Rechnern ohne BACKUP_ROOT schlaegt es fehl
        (Frontend zeigt dann sein onerror-Fallback), echte GAMS-Objekte sind nicht betroffen.
        """
        m = _LOCAL_IMAGE_RE.match(self.path.split("?")[0])
        if not m:
            self.send_error(404, "invalid local-image path")
            return
        collection, object_id, filename = m.group(1), m.group(2), m.group(3)
        if collection not in _VALID_COLLECTION:
            self.send_error(404, "unknown collection")
            return
        subdir = COLLECTIONS[collection]["subdir"]
        base = (BACKUP_ROOT / subdir / object_id / "images").resolve()
        target = (base / filename).resolve()
        # Traversal-Schutz: target muss innerhalb des images-Ordners liegen
        if base not in target.parents or not target.is_file():
            self.send_error(404, "image not found")
            return
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "image/jpeg")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if not self._check_host():
            self._discard_unread_body()
            return
        if not self.path.startswith("/api/"):
            self.send_error(404)
            self._discard_unread_body()
            return

        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if not 0 <= length <= MAX_BODY:
            self.close_connection = True
            self._json_response({"error": "Ungültige Länge der Anfrage"}, status=400)
            self._discard_unread_body()
            return
        body = self.rfile.read(length)
        # Checked after reading: Windows drops a connection answered before that.
        if "Origin" in self.headers and not self._cors_origin():
            self._json_response({"error": "Fremder Origin"}, status=403)
            return
        if self.headers.get_content_type() != "application/json":
            self._json_response(
                {"error": "Content-Type application/json erforderlich"}, status=415
            )
            return
        try:
            data = json.loads(body)
        except (ValueError, RecursionError):
            data = None
        if not isinstance(data, dict):
            self._json_response({"error": "Ungültiges JSON"}, status=400)
            return

        handler = {
            "/api/approve": handle_approve,
            "/api/edit": handle_edit,
            "/api/consult": handle_consult,
        }.get(self.path)
        if not handler:
            self._json_response({"error": f"Unbekannter Endpunkt: {self.path}"}, status=404)
            return
        self._answer(lambda: handler(data))

    def _discard_unread_body(self) -> None:
        """Take what the client still sends after a refusal, for a second at most.

        Windows discards the answer when a connection closes with unread data.
        """
        self.close_connection = True
        deadline = time.monotonic() + 1
        try:
            self.connection.shutdown(socket.SHUT_WR)
            while (left := deadline - time.monotonic()) > 0:
                self.connection.settimeout(left)
                if not self.rfile.read1(65536):
                    break
        except OSError:
            pass  # The client is gone or silent, and the answer has been sent.

    def _answer(self, action) -> None:
        """Run one access to results/ and send its outcome, also when it fails.

        A dropped connection would look to the viewer like a stopped server.
        """
        try:
            with _RESULTS_LOCK:
                result = action()
        except Exception as e:
            traceback.print_exc()
            result = {"error": f"Fehler im Prüfserver: {type(e).__name__}: {e}", "status_code": 500}
        self._json_response(result, status=result.get("status_code") or (400 if "error" in result else 200))

    def _cors_origin(self) -> str:
        """Return the Origin if it is this server's own address, else ""."""
        origin = self.headers.get("Origin", "")
        # _check_host() has limited the Host header to localhost and 127.0.0.1.
        return origin if origin == f"http://{self.headers.get('Host')}" else ""

    def _json_response(self, data: dict, status: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8", "replace")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        origin = self._cors_origin()
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        """Handle CORS preflight."""
        if not self._check_host():
            return
        self.send_response(204)
        origin = self._cors_origin()
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def log_message(self, format, *args):
        """Suppress default access logs for static files, show API calls.

        args[0] ist nur bei Zugriffslogs die Request-Zeile. log_error() ruft
        uns als log_message("code %d, message %s", code, msg) auf — dort ist
        args[0] ein int. Ohne die isinstance-Pruefung wirft das TypeError,
        der Handler-Thread stirbt und der Client sieht statt eines sauberen
        404 einen Verbindungsabbruch. Fehler werden bewusst durchgelassen:
        stille 404 machen genau solche Faelle unnoetig schwer zu finden.
        """
        first = args[0] if args else ""
        if not isinstance(first, str) or "/api/" in first:
            super().log_message(format, *args)


class ReviewServer(ThreadingHTTPServer):
    # On Windows this option lets a second server take the same port, and the
    # browser would talk to either of them.
    allow_reuse_address = os.name != "nt"


def main():
    parser = argparse.ArgumentParser(description="SZD-HTR: lokaler Prüfserver")
    parser.add_argument("--port", "-p", type=int, default=8000, help="Port (Default: 8000)")
    parser.add_argument("--rebuild", action="store_true", help="Viewer-Daten vor dem Start neu bauen")
    args = parser.parse_args()

    if args.rebuild:
        build = subprocess.run([sys.executable, str(Path(__file__).parent / "build_viewer_data.py")])
        if build.returncode:
            sys.exit("Die Viewer-Daten ließen sich nicht bauen, der Server startet nicht.")

    try:
        server = ReviewServer(("127.0.0.1", args.port), SZDHandler)
    except OSError as e:
        sys.exit(f"Port {args.port} ist nicht frei ({e}). Läuft der Prüfserver schon? Sonst --port 5501 versuchen.")
    print(f"SZD-HTR Prüfserver: http://localhost:{args.port}")
    print(f"  Korrekturen und Freigaben gehen nach {RESULTS_BASE}")
    if default_reviewer() == UNKNOWN_REVIEWER:
        print("  Kein Name bekannt. Im Browser festlegen oder SZD_REVIEWER setzen.")
    else:
        print(f"  Vorgeschlagener Name: {default_reviewer()}")
    print("  Beenden mit Strg+C")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer beendet.")
        server.server_close()


if __name__ == "__main__":
    main()
