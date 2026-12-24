"""Lokaler Entwicklungsserver fuer SZD-HTR: Frontend + API fuer Reviews/Edits.

Ersetzt den VS Code Live Server. Schreibt Approve/Edit direkt in die Pipeline-JSONs.

Usage:
  python pipeline/serve.py              # Port 8000
  python pipeline/serve.py --port 5501  # Anderer Port

API-Endpunkte (nur lokal):
  POST /api/approve     — Objekt als geprueft markieren
  POST /api/edit        — Editierte Seiten speichern + approve
  GET  /api/object      — Aktueller Text und Pruefstand eines Objekts
  GET  /api/status      — Server-Status + vorgeschlagener Reviewer-Name
  GET  /api/git-status  — Uncommitted-Aenderungen unter results/

Reviewer-Zuschreibung: das Frontend sendet `reviewed_by` mit; fehlt der Wert,
greift `reviewer.default_reviewer()` (SZD_REVIEWER -> git config user.name).

POST verlangt `Content-Type: application/json` und, wenn ein Origin mitkommt,
die eigene Adresse. Sonst koennte jede offene Webseite Ergebnisse aendern.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from datetime import datetime, timezone
from http.server import HTTPServer, SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

# Pipeline imports
sys.path.insert(0, str(Path(__file__).parent))
from config import BACKUP_ROOT, COLLECTIONS, RESULTS_BASE
from reviewer import clean_reviewer, default_reviewer, record_reviewer

DOCS_DIR = Path(__file__).parent.parent / "docs"
_VALID_OBJECT_ID = re.compile(r"^o_szd\.[0-9a-zA-Z._-]+$")
_VALID_COLLECTION = frozenset(COLLECTIONS.keys())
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
        return f"Ungueltige object_id: {object_id}"
    if collection not in _VALID_COLLECTION:
        return f"Ungueltige collection: {collection}"
    return None


def find_result_file(object_id: str, collection: str, model: str = "") -> Path | None:
    """Find the result JSON file for an object."""
    col_dir = RESULTS_BASE / collection
    if not col_dir.exists():
        return None

    # Try exact match with model
    if model:
        path = col_dir / f"{object_id}_{model}.json"
        if path.exists():
            return path

    # Fallback: prefer primary model (flash-lite-preview)
    primary = col_dir / f"{object_id}_gemini-3.1-flash-lite-preview.json"
    if primary.exists():
        return primary

    # Last resort: glob
    candidates = list(col_dir.glob(f"{object_id}_*.json"))
    candidates = [c for c in candidates if not c.stem.endswith(
        ("_consensus", "_layout", "_gt_draft", "_judge_data")
    )]
    if len(candidates) == 1:
        return candidates[0]
    return None


def _check_expected_reviewed_at(data: dict, result: dict) -> dict | None:
    """Return a 409 conflict payload if expected_reviewed_at disagrees with disk."""
    if "expected_reviewed_at" not in data:
        return None
    expected = data.get("expected_reviewed_at") or None
    current = (result.get("review") or {}).get("reviewed_at") or None
    if expected != current:
        return {
            "error": "Objekt wurde inzwischen geändert, bitte neu laden.",
            "conflict": True,
            "current_reviewed_at": current,
            "status_code": 409,
        }
    return None


def _write_result(path: Path, result: dict) -> dict | None:
    """Back up and replace a result file, or return an error payload.

    A write that breaks off reaches only the temporary file.
    """
    temporary = path.with_suffix(".json.tmp")
    try:
        shutil.copy2(path, path.with_suffix(".json.bak"))
        temporary.write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        os.replace(temporary, path)
    except (OSError, UnicodeError) as e:
        temporary.unlink(missing_ok=True)
        return {"error": f"Schreibfehler: {e}"}
    return None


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
                "error": f"Ungueltige page_position: {page_pos} (erlaubt: 1..{len(result_pages)})",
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
    """Current page texts and review block of one object.

    The files in docs/data are as old as their last build, so the viewer would
    otherwise answer for a review state that a correction has already replaced.
    """
    if err := _validate_ids(object_id, collection):
        return {"error": err}
    result_path = find_result_file(object_id, collection)
    if not result_path:
        return {"error": f"Ergebnis-Datei nicht gefunden: {object_id} in {collection}", "status_code": 404}
    result = json.loads(result_path.read_text(encoding="utf-8"))
    pages = result.get("result", {}).get("pages") or []
    return {
        "review": result.get("review"),
        "pages": [
            {"transcription": p.get("transcription", ""), "notes": p.get("notes", "")}
            for p in pages
        ],
    }


def handle_approve(data: dict) -> dict:
    """Write review.status to the result JSON (approved, agent_verified or gt_verified)."""
    object_id = data.get("object_id", "")
    collection = data.get("collection", "")
    model = data.get("model", "")
    reviewer = clean_reviewer(data.get("reviewed_by"))
    status = data.get("status", "approved")

    if status not in ("approved", "agent_verified", "gt_verified"):
        return {"error": f"Ungültiger Status: {status}"}
    if not object_id or not collection:
        return {"error": "object_id und collection sind Pflichtfelder."}
    if err := _validate_ids(object_id, collection):
        return {"error": err}

    result_path = find_result_file(object_id, collection, model)
    if not result_path:
        return {"error": f"Ergebnis-Datei nicht gefunden: {object_id} in {collection}"}

    result = json.loads(result_path.read_text(encoding="utf-8"))
    result_pages = result.get("result", {}).get("pages") or []
    if not result_pages:
        return {
            "error": "Objekt hat keine transkribierten Seiten und kann nicht freigegeben werden.",
            "status_code": 400,
        }
    if conflict := _check_expected_reviewed_at(data, result):
        return conflict

    now_iso = datetime.now(timezone.utc).isoformat()
    review = dict(result.get("review") or {})
    review["status"] = status
    review["edited_pages"] = list(review.get("edited_pages") or [])
    review["reviewed_by"] = reviewer
    review["reviewed_at"] = now_iso
    record_reviewer(review, data.get("reviewed_by"))
    if status == "agent_verified":
        review["agent_model"] = data.get("agent_model", "claude-opus-4-6")
        if "errors_found" in data:
            review["errors_found"] = data["errors_found"]
        if "estimated_accuracy" in data:
            review["estimated_accuracy"] = data["estimated_accuracy"]

    result["review"] = review

    if err := _write_result(result_path, result):
        return err

    print(f"  {status.upper()}: {result_path.name} (by {reviewer})")
    return {
        "ok": True,
        "file": result_path.name,
        "status": status,
        "reviewed_at": now_iso,
    }


def handle_edit(data: dict) -> dict:
    """Write edited pages + review status to the result JSON."""
    object_id = data.get("object_id", "")
    collection = data.get("collection", "")
    model = data.get("model", "")
    reviewer = clean_reviewer(data.get("reviewed_by"))
    status = data.get("status", "approved")
    pages = data.get("pages", [])

    if not object_id or not collection:
        return {"error": "object_id und collection sind Pflichtfelder."}
    if err := _validate_ids(object_id, collection):
        return {"error": err}

    result_path = find_result_file(object_id, collection, model)
    if not result_path:
        return {"error": f"Ergebnis-Datei nicht gefunden: {object_id} in {collection}"}

    result = json.loads(result_path.read_text(encoding="utf-8"))
    result_pages = result.get("result", {}).get("pages") or []
    if not result_pages:
        return {
            "error": "Objekt hat keine transkribierten Seiten und kann nicht bearbeitet werden.",
            "status_code": 400,
        }
    if conflict := _check_expected_reviewed_at(data, result):
        return conflict

    # Resolve all target pages before mutating so an invalid/ambiguous entry leaves disk untouched
    resolved: list[tuple[dict, dict]] = []
    for export_page in pages:
        rp, err = resolve_target_page(export_page, result_pages)
        if err:
            return err
        if rp is not None:
            resolved.append((export_page, rp))

    now_iso = datetime.now(timezone.utc).isoformat()
    edited_page_nums = []
    for export_page, rp in resolved:
        if export_page.get("transcription") is not None:
            old_text = rp.get("transcription", "")
            new_text = export_page["transcription"]
            if old_text != new_text:
                # immutable raw LLM stream, set once on first edit;
                # "transcription" remains the working text
                if "transcription_llm" not in rp:
                    rp["transcription_llm"] = old_text
                history = rp.get("edit_history", [])
                history.append({
                    "original_transcription": old_text,
                    "edited_by": reviewer,
                    "edited_at": now_iso,
                    "source": "human",
                })
                rp["edit_history"] = history
            rp["transcription"] = new_text
        if "notes" in export_page and export_page["notes"] is not None:
            old_notes = rp.get("notes", "")
            new_notes = export_page["notes"]
            if old_notes != new_notes:
                history = rp.get("edit_history", [])
                history.append({
                    "field": "notes",
                    "original_notes": old_notes,
                    "edited_by": reviewer,
                    "edited_at": now_iso,
                    "source": "human",
                })
                rp["edit_history"] = history
                rp["notes"] = new_notes
        page_num = rp.get("page")
        if page_num is None:
            page_num = export_page.get("page")
        if page_num is not None:
            edited_page_nums.append(page_num)

    if status not in ("approved", "gt_verified"):
        status = "approved"

    review = dict(result.get("review") or {})
    existing_edited = review.get("edited_pages") or []
    merged_edited = sorted(set(existing_edited) | set(edited_page_nums))
    review["status"] = status
    review["edited_pages"] = merged_edited
    review["reviewed_by"] = reviewer
    review["reviewed_at"] = now_iso
    record_reviewer(review, data.get("reviewed_by"))
    result["review"] = review

    if err := _write_result(result_path, result):
        return err

    print(f"  {status.upper()}: {result_path.name} -- {len(edited_page_nums)} Seite(n) (by {reviewer})")
    return {
        "ok": True,
        "file": result_path.name,
        "status": status,
        "edited_pages": merged_edited,
        "reviewed_at": now_iso,
    }


def git_status_results() -> dict:
    """Return the count and first filenames of uncommitted changes under results/."""
    repo_root = Path(__file__).parent.parent
    try:
        proc = subprocess.run(
            ["git", "status", "--porcelain", "results/"],
            cwd=str(repo_root), capture_output=True, text=True, timeout=10,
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


def rebuild_viewer_data() -> dict:
    """Run build_viewer_data.py to refresh docs/data/."""
    try:
        proc = subprocess.run(
            [sys.executable, str(Path(__file__).parent / "build_viewer_data.py")],
            capture_output=True, text=True, timeout=60,
        )
        if proc.returncode == 0:
            print("  REBUILD: Viewer-Daten aktualisiert")
            return {"ok": True, "output": proc.stdout[-500:] if proc.stdout else ""}
        else:
            print(f"  REBUILD FEHLER: {proc.stderr[-300:]}")
            return {"error": proc.stderr[-300:]}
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
            with _RESULTS_LOCK:
                result = read_object(query.get("object_id", ""), query.get("collection", ""))
            status = result.get("status_code") or (400 if "error" in result else 200)
            self._json_response(result, status=status)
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
            return
        if not self.path.startswith("/api/"):
            self.send_error(404)
            return

        # Read body
        length = int(self.headers.get("Content-Length", 0))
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
            data = json.loads(body) if body else {}
        except json.JSONDecodeError:
            self._json_response({"error": "Ungültiges JSON"}, status=400)
            return

        # Route
        with _RESULTS_LOCK:
            if self.path == "/api/approve":
                result = handle_approve(data)
            elif self.path == "/api/edit":
                result = handle_edit(data)
            elif self.path == "/api/rebuild":
                result = rebuild_viewer_data()
            else:
                result = {"error": f"Unbekannter Endpunkt: {self.path}", "status_code": 404}

        status = result.get("status_code") or (400 if "error" in result else 200)
        self._json_response(result, status=status)

    def _cors_origin(self) -> str:
        """Return the Origin if it is this server's own address, else ""."""
        origin = self.headers.get("Origin", "")
        # _check_host() has limited the Host header to localhost and 127.0.0.1.
        return origin if origin == f"http://{self.headers.get('Host')}" else ""

    def _json_response(self, data: dict, status: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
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


def main():
    parser = argparse.ArgumentParser(
        description="SZD-HTR Lokaler Entwicklungsserver mit Review-API"
    )
    parser.add_argument("--port", "-p", type=int, default=8000,
                        help="Port (Default: 8000)")
    parser.add_argument("--rebuild", action="store_true",
                        help="Viewer-Daten beim Start neu bauen")
    args = parser.parse_args()

    if args.rebuild:
        print("Baue Viewer-Daten...")
        rebuild_viewer_data()

    server = ThreadingHTTPServer(("127.0.0.1", args.port), SZDHandler)
    print(f"\nSZD-HTR Dev-Server laeuft auf http://127.0.0.1:{args.port}")
    print(f"  Frontend:   http://127.0.0.1:{args.port}/index.html")
    print(f"  API Status: http://127.0.0.1:{args.port}/api/status")
    print(f"  Docs-Dir:   {DOCS_DIR}")
    print(f"  Reviewer:   {default_reviewer()}"
          f"{'   <- SZD_REVIEWER oder git config user.name setzen!' if default_reviewer() == 'Unbekannt' else ''}")
    print(f"\nAPI-Endpunkte:")
    print(f"  POST /api/approve  -- Objekt als geprueft markieren")
    print(f"  POST /api/edit     -- Editierte Seiten speichern")
    print(f"  POST /api/rebuild  -- Viewer-Daten neu bauen")
    print(f"\nStrg+C zum Beenden.\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer beendet.")
        server.server_close()


if __name__ == "__main__":
    main()
