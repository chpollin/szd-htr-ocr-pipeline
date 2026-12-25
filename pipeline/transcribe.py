"""SZD-HTR Batch-Transkription: Einzelobjekte oder ganze Sammlungen transkribieren.

Needs GOOGLE_API_KEY, HTR_MODEL and the image backup under SZD_BACKUP_ROOT.

An object that already has a result of any model is skipped. --incomplete runs
the objects whose result lacks text, --force also the complete ones. Neither
touches an object that somebody has corrected, checked or annotated, and a run
that brings less text than the stored result leaves it in place.
"""

import argparse
import functools
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from config import (
    BACKUP_ROOT, BATCH_DELAY, CHUNK_SIZE, COLLECTIONS, DATA_DIR, GOOGLE_API_KEY,
    GROUP_LABELS, MODEL, PROMPTS_DIR, RESULTS_BASE, results_dir_for,
)
from quality_signals import UNANSWERED_NOTE, compute_signals, find_unassigned_pages, is_untranscribed
from result_files import find_result_file, has_human_work, list_result_files, read_json, write_json
from tei_context import (
    context_from_backup_metadata, format_context, list_tei_objects,
    parse_tei_for_object, resolve_group,
)


# --- Prompts ---

def load_prompt(filename: str) -> str:
    """Load prompt text from a markdown file, extracting content from code blocks."""
    path = PROMPTS_DIR / filename
    text = path.read_text(encoding="utf-8")
    blocks = re.findall(r"```\n(.*?)```", text, re.DOTALL)
    if not blocks:
        print(f"WARNUNG: Kein Codeblock in {filename}, verwende gesamten Text")
        return text.strip()
    if len(blocks) > 1:
        print(f"WARNUNG: {len(blocks)} Codeblöcke in {filename}, verwende ersten")
    return blocks[0].strip()


SYSTEM_PROMPT = load_prompt("system.md")

GROUP_PROMPTS = {
    "kurztext": load_prompt("group_d_kurztext.md"),
    "handschrift": load_prompt("group_a_handschrift.md"),
    "typoskript": load_prompt("group_b_typoskript.md"),
    "formular": load_prompt("group_c_formular.md"),
    "tabellarisch": load_prompt("group_e_tabellarisch.md"),
    "korrekturfahne": load_prompt("group_f_korrekturfahne.md"),
    "konvolut": load_prompt("group_g_konvolut.md"),
    "zeitungsausschnitt": load_prompt("group_h_zeitungsausschnitt.md"),
    "korrespondenz": load_prompt("group_i_korrespondenz.md"),
}

OBJECT_PROMPTS_DIR = PROMPTS_DIR / "objects"


def load_object_prompt(object_id: str) -> str | None:
    """Load object-specific prompt if it exists. Returns None if no override."""
    prompt_path = OBJECT_PROMPTS_DIR / f"{object_id}.md"
    if prompt_path.exists():
        return load_prompt(f"objects/{object_id}.md")
    return None


# --- Object Discovery ---

@functools.lru_cache(maxsize=1)
def _tei_owner_index() -> dict:
    """PID (o:szd.N) -> Sammlung, aus den TEI-Katalogen aller Sammlungen.

    Die maßgebliche Sammlungszugehörigkeit steht in der TEI, nicht im Backup-Layout.
    Die korrespondenzen-TEI liefert hier 0 PIDs -- kein Parser-Bug, sondern eine
    Granularitätsfrage: sie katalogisiert auf Konvolut-Ebene (o:szd.korrespondenzen.NAME,
    231 Briefpartner), nicht auf numerischer Einzelbrief-Ebene; es gibt schlicht keine
    o:szd.N-Objekt-PID und keine Brücke (auch metadata.json/mets.xml führen den Konvolut
    nicht). Daher laufen alle korrespondenzen-Objekte über den Backup-Fallback in
    _canonical_collection. Bei realer Doppellistung (z.B. o:szd.118 steht in der
    lebensdokumente- UND der werke-TEI) gewinnt via setdefault die in COLLECTIONS zuerst
    eingetragene Sammlung -- diese Reihenfolge ist also scharf, nicht beliebig
    (Regression: test_canonical_collection.py)."""
    idx: dict[str, str] = {}
    for col, meta in COLLECTIONS.items():
        tei = DATA_DIR / meta["tei"]
        if tei.exists():
            for pid in list_tei_objects(tei):
                idx.setdefault(pid, col)
    return idx


def _canonical_collection(object_id: str) -> str | None:
    """Kanonische Sammlung eines Objekts.

    1. Steht die PID in einer TEI -> deren Sammlung (eindeutiger Katalog).
    2. Sonst (in KEINER TEI, z.B. o_szd.76/77/175/176/179): erste Sammlung in
       COLLECTIONS-Reihenfolge, deren Backup das Objekt physisch enthält.

    So werden Objekte, die im Backup faelschlich in mehreren Sammlungs-Subdirs liegen
    (34 lebensdokumente-Objekte tauchen auch unter korrespondenzen/ auf), genau EINER
    Sammlung zugeordnet statt doppelt transkribiert."""
    owner = _tei_owner_index().get(object_id.replace("_", ":"))
    if owner is not None:
        return owner
    for col, meta in COLLECTIONS.items():
        if (BACKUP_ROOT / meta["subdir"] / object_id / "metadata.json").exists():
            return col
    return None


def discover_objects(collection: str) -> list[dict]:
    """Objekte einer Sammlung aus dem Backup auflisten -- kanonisch gefiltert.

    Objekte, die laut TEI (bzw. Backup-Tie-Break) einer ANDEREN Sammlung gehoeren,
    werden uebersprungen, damit dieselbe PID nicht in zwei Sammlungen transkribiert
    wird (siehe _canonical_collection)."""
    subdir = COLLECTIONS[collection]["subdir"]
    base = BACKUP_ROOT / subdir
    if not base.exists():
        raise FileNotFoundError(f"Bild-Backup nicht gefunden: {base}. SZD_BACKUP_ROOT zeigt auf {BACKUP_ROOT}.")
    objects = []
    skipped = 0
    for obj_dir in sorted(base.glob("o_szd.*")):
        if not ((obj_dir / "metadata.json").exists() and (obj_dir / "images").exists()):
            continue
        if _canonical_collection(obj_dir.name) != collection:
            skipped += 1
            continue
        objects.append({
            "object_id": obj_dir.name,
            "collection": collection,
        })
    if skipped:
        print(f"  ({skipped} Objekte uebersprungen: kanonisch andere Sammlung)")
    return objects


# --- Context Resolution ---

def resolve_context(object_id: str, collection: str) -> tuple[str, str, dict]:
    """Resolve group, context, and metadata for an object.

    Returns (group, context_string, metadata_dict).
    """
    pid = object_id.replace("_", ":")
    tei_file = DATA_DIR / COLLECTIONS[collection]["tei"]
    metadata = parse_tei_for_object(tei_file, pid)

    if metadata is None:
        subdir = COLLECTIONS[collection]["subdir"]
        meta_path = BACKUP_ROOT / subdir / object_id / "metadata.json"
        if meta_path.exists():
            metadata = context_from_backup_metadata(meta_path)
        else:
            metadata = {}

    group = resolve_group(metadata, collection)
    context = format_context(metadata)
    return group, context, metadata


# --- Image Loading ---

def load_images(object_id: str, collection: str, max_images: int = 0) -> list[tuple[str, bytes]]:
    """Load images for an object from the backup directory."""
    subdir = COLLECTIONS[collection]["subdir"]
    img_dir = BACKUP_ROOT / subdir / object_id / "images"
    if not img_dir.exists():
        raise FileNotFoundError(f"Bildverzeichnis nicht gefunden: {img_dir}")
    img_paths = sorted(img_dir.glob("IMG_*.jpg"), key=lambda p: int(p.stem.split("_")[1]))
    if not img_paths:
        raise FileNotFoundError(f"Keine Bilder gefunden in {img_dir}")
    images = []
    for img_path in img_paths:
        images.append((img_path.name, img_path.read_bytes()))
        if max_images and len(images) >= max_images:
            break
    return images


def load_backup_metadata(object_id: str, collection: str) -> dict:
    """Load backup metadata.json for GAMS URLs."""
    subdir = COLLECTIONS[collection]["subdir"]
    meta_path = BACKUP_ROOT / subdir / object_id / "metadata.json"
    if meta_path.exists():
        return json.loads(meta_path.read_text(encoding="utf-8"))
    return {}


# --- JSON Parsing ---

def _strip_codeblock(text: str) -> tuple[str, bool]:
    """Strip markdown code fences if present. Returns (cleaned, was_stripped)."""
    stripped = text.strip()
    if stripped.startswith("```"):
        # Remove opening fence (```json or ```)
        first_nl = stripped.index("\n") if "\n" in stripped else len(stripped)
        stripped = stripped[first_nl + 1:]
        # Remove closing fence
        if stripped.rstrip().endswith("```"):
            stripped = stripped.rstrip()[:-3].rstrip()
        return stripped, True
    return text, False


def _fix_invalid_escapes(text: str) -> tuple[str, list[str]]:
    """Fix invalid JSON escape sequences like \\j, \\k etc.

    Returns (fixed_text, list of fixes applied).
    """
    valid_after_backslash = set('"\\bfnrtu/')
    fixes = []
    result = []
    i = 0
    while i < len(text):
        if text[i] == '\\' and i + 1 < len(text):
            nxt = text[i + 1]
            if nxt in valid_after_backslash:
                result.append(text[i])
                result.append(nxt)
                i += 2
            else:
                fixes.append(f"\\{nxt}")
                result.append(nxt)
                i += 2
        else:
            result.append(text[i])
            i += 1
    return ''.join(result), fixes


def _repair_json(text: str) -> str:
    """Fix trailing commas and unescaped control characters in JSON strings."""
    import re
    # Remove trailing commas before ] or }
    result = re.sub(r',\s*([}\]])', r'\1', text)
    # Escape raw control characters inside strings (newlines, tabs within values)
    # Strategy: walk through, inside strings escape bare \n \r \t
    out = []
    in_string = False
    i = 0
    while i < len(result):
        ch = result[i]
        if ch == '"' and (i == 0 or result[i - 1] != '\\'):
            in_string = not in_string
            out.append(ch)
        elif in_string and ch == '\n':
            out.append('\\n')
        elif in_string and ch == '\r':
            out.append('\\r')
        elif in_string and ch == '\t':
            out.append('\\t')
        else:
            out.append(ch)
        i += 1
    return ''.join(out)


def _extract_json_object(text: str) -> str | None:
    """Try to extract the outermost {...} from text, handling truncation."""
    start = text.find('{')
    if start < 0:
        return None
    # Find matching closing brace
    depth = 0
    in_str = False
    for i in range(start, len(text)):
        ch = text[i]
        if ch == '"' and (i == 0 or text[i - 1] != '\\'):
            in_str = not in_str
        elif not in_str:
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    return text[start:i + 1]
    # Truncated: try closing open structures
    # Close open strings, arrays, objects
    tail = text[start:]
    if in_str:
        tail += '"'
    for _ in range(depth):
        tail += '}'
    # Attempt to close open arrays too
    open_arrays = tail.count('[') - tail.count(']')
    for _ in range(max(0, open_arrays)):
        tail += ']'
    return tail


def _salvage_pages(text: str) -> list[dict]:
    """Take the complete page objects from the start of a broken "pages" array.

    The typical total failure is a response that starts as valid JSON and then
    falls into a repetition loop inside one transcription string (\\n, [?],
    [...], ~~ ~~) until the output limit cuts it off. Every page object before
    that point is intact. Decoding stops at the first object that does not
    parse; nothing after it is used, so page order is preserved.
    """
    import re
    m = re.search(r'"pages"\s*:\s*\[', text)
    if not m:
        return []
    decoder = json.JSONDecoder(strict=False)  # tolerate raw control chars in strings
    pages = []
    pos = m.end()
    while True:
        while pos < len(text) and text[pos] in " \t\r\n,":
            pos += 1
        if pos >= len(text) or text[pos] != "{":
            break
        try:
            obj, pos = decoder.raw_decode(text, pos)
        except json.JSONDecodeError:
            break
        if not isinstance(obj, dict) or "page" not in obj:
            break
        pages.append(obj)
    return pages


def untranscribed_placeholder(page_nr: int, reason: str) -> dict:
    """Placeholder for a scan that was sent but came back without transcription.

    The notes prefix is what quality_signals recognises (UNTRANSCRIBED_PREFIXES):
    such a page is counted as untranscribed, not as a blank page.
    """
    return {
        "page": page_nr,
        "transcription": "",
        "notes": f"Nicht transkribiert: {reason}",
    }


def _scan_number(name: object) -> int | None:
    match = re.fullmatch(r"\[?IMG_(\d+)(?:\.jpg)?\]?", name) if isinstance(name, str) else None
    return int(match[1]) if match else None


def assign_pages(pages: list[dict], scans: list[int], broken_off: bool = False) -> tuple[list[dict], bool]:
    """Give every returned page the number of its scan. Returns (pages, unclear).

    Models leave out blank versos, count from 1 in every chunk or copy the
    printed page numbers. The scan name the model repeats is the best evidence,
    then its page number, then the order. `unclear` says that texts may stand
    beside the wrong scan. Pages beyond the last scan get the number None.
    """
    first = scans[0]
    named = [_scan_number(p.pop("image", None)) for p in pages]
    counted = [int(n) if re.fullmatch(r"\d+", n := str(p.get("page"))) else None for p in pages]
    local = [None if n is None else n + first - 1 for n in counted]
    for numbers in (named, counted, local):
        if len(set(numbers)) == len(numbers) and set(numbers) <= set(scans):
            # Numbered without a gap but too few: the model may have skipped scans in between.
            unclear = (
                numbers is not named and not broken_off
                and len(numbers) < len(scans) and numbers == scans[:len(numbers)]
            )
            break
    else:
        numbers = [*scans, *[None] * len(pages)][:len(pages)]
        unclear = len(pages) != len(scans)
    for page, number in zip(pages, numbers):
        page["page"] = number
    return pages, unclear


def _as_result(parsed: object, text: str) -> dict:
    """Bring an answer into the form {"pages": [...]}, or {"raw": text} if it holds no pages."""
    if isinstance(parsed, list):
        parsed = {"pages": parsed}
    if not isinstance(parsed, dict) or "raw" in parsed:
        return {"raw": text}
    pages = [p for p in parsed.get("pages") or [] if isinstance(p, dict)] if isinstance(parsed.get("pages"), list) else []
    if not pages:
        return {"raw": text}
    for page in pages:
        for key in ("transcription", "notes"):
            value = page.get(key)
            page[key] = value if isinstance(value, str) else "" if value is None else str(value)
    return {**parsed, "pages": pages}


def parse_api_response(text: str, object_id: str) -> tuple[dict, list[str]]:
    """Parse API response text into JSON, with sanitization.

    Returns (parsed_dict, log_messages).
    """
    log = []

    if not text:
        log.append(f"WARNUNG {object_id}: Leere API-Antwort, speichere Rohtext")
        return {"raw": ""}, log

    # Step 1: Try direct parse
    try:
        return json.loads(text), log
    except json.JSONDecodeError:
        pass

    # Step 2: Strip markdown codeblocks
    cleaned, was_stripped = _strip_codeblock(text)
    if was_stripped:
        log.append(f"FIX {object_id}: Markdown-Codeblock entfernt")
        try:
            return json.loads(cleaned), log
        except json.JSONDecodeError:
            pass
    else:
        cleaned = text

    # Step 3: Fix invalid escape sequences
    fixed, fixes = _fix_invalid_escapes(cleaned)
    if fixes:
        unique = sorted(set(fixes))
        log.append(f"FIX {object_id}: Ungueltige Escapes repariert: {', '.join(unique)}")
        try:
            return json.loads(fixed), log
        except json.JSONDecodeError:
            pass
    else:
        fixed = cleaned

    # Step 4: Fix trailing commas and control characters
    repaired = _repair_json(fixed)
    if repaired != fixed:
        log.append(f"FIX {object_id}: JSON repariert (trailing commas / Steuerzeichen)")
        try:
            return json.loads(repaired), log
        except json.JSONDecodeError:
            pass

    # Step 5: Try to extract JSON object from surrounding garbage
    extracted = _extract_json_object(repaired)
    if extracted:
        log.append(f"FIX {object_id}: JSON-Objekt aus Antwort extrahiert")
        try:
            return json.loads(extracted), log
        except json.JSONDecodeError:
            pass

    # Step 6: Keep the complete page objects before the point of failure
    pages = _salvage_pages(fixed)
    if pages:
        log.append(f"FIX {object_id}: Antwort abgebrochen, {len(pages)} vollstaendige "
                   f"Seiten aus dem Anfang uebernommen")
        return {
            "pages": pages,
            "confidence": "low",
            "confidence_notes": "Modellantwort abgebrochen; nur die vollstaendigen "
                                "Seiten vor dem Abbruch sind uebernommen.",
            "salvage": {"pages_recovered": len(pages), "response_chars": len(text)},
        }, log

    # Still failed
    log.append(f"WARNUNG {object_id}: JSON nicht parsebar nach Bereinigung, speichere Rohtext")
    return {"raw": text}, log


# --- Chunking ---


_NON_RETRYABLE_STATUS_RE = re.compile(r"\b(?:400|401|403|404)\b")
_RETRYABLE_STATUS_RE = re.compile(r"\b(?:429|500|502|503|504)\b")
_NON_RETRYABLE_TOKENS = (
    "unauthenticated",
    "permission_denied",
    "invalid_argument",
    "api_key_invalid",
    "api key not valid",
)
_RETRYABLE_TOKENS = (
    "resource_exhausted",
    "rate limit",
    "rate_limit",
    "ratelimit",
    "too many requests",
    "quota",
    "timeout",
    "timed out",
    "deadline",
    "unavailable",
    "overloaded",
)


def _is_retryable_api_error(exc: Exception) -> bool:
    """Distinguish transient API errors from non-retryable auth/client errors.

    Checks numeric status codes first (on exc.code / exc.status_code and in the
    message), then explicit phrases. Avoids matching bare "rate" because SDK
    error messages contain "generateContent".
    """
    # httpx names its connection errors ConnectError, ReadError, RemoteProtocolError ...
    if isinstance(exc, (TimeoutError, ConnectionError)) or type(exc).__module__.startswith("httpx"):
        return True

    code = getattr(exc, "code", None)
    if code is None:
        code = getattr(exc, "status_code", None)
    if isinstance(code, int):
        if code in (429, 500, 502, 503, 504):
            return True
        if code in (400, 401, 403, 404):
            return False

    err_str = str(exc).lower()
    if _NON_RETRYABLE_STATUS_RE.search(err_str) or any(
        tok in err_str for tok in _NON_RETRYABLE_TOKENS
    ):
        return False
    if _RETRYABLE_STATUS_RE.search(err_str) or any(
        tok in err_str for tok in _RETRYABLE_TOKENS
    ):
        return True
    return False


class ApiRefusedError(Exception):
    """The provider refuses the key or does not know the model, so no further call can succeed."""


def _is_refusal(exc: Exception) -> bool:
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    # The Gemini API answers an invalid key with 400.
    if re.search(r"api.key.(?:not.valid|invalid)", str(exc), re.IGNORECASE):
        return True
    return code in (401, 403, 404) or (
        not isinstance(code, int) and bool(re.match(r"(?:401|403|404)\b", str(exc)))
    )


def _call_api(client, parts, object_id, label="", *, model=MODEL, system=SYSTEM_PROMPT):
    """Single API call with exponential backoff. Returns (result_text, success)."""
    prefix = f"  {label} " if label else "  "
    response = None
    last_error = None
    for attempt in range(4):
        try:
            response = client.models.generate_content(
                model=model,
                contents=parts,
                config=_genai().types.GenerateContentConfig(
                    system_instruction=system,
                    temperature=0.1,
                ),
            )
            break
        except Exception as e:
            last_error = e
            if _is_retryable_api_error(e):
                wait = (2 ** attempt) * 5
                print(
                    f"{prefix}TRANSIENTER FEHLER (Versuch {attempt + 1}/4): "
                    f"warte {wait}s... ({e})"
                )
                time.sleep(wait)
            else:
                print(f"{prefix}FEHLER bei API-Aufruf: {e}")
                if _is_refusal(e):
                    raise ApiRefusedError(str(e)) from e
                return None, False
    if response is None:
        print(f"{prefix}FEHLER: API-Aufruf nach 4 Versuchen gescheitert: {last_error}")
        return None, False

    result_text = response.text
    for candidate in getattr(response, "candidates", None) or []:
        reason = getattr(candidate.finish_reason, "name", candidate.finish_reason)
        if reason not in (None, "STOP"):
            print(f"{prefix}WARNUNG: Antwort beendet mit {reason}")
    if not result_text:
        print(f"{prefix}WARNUNG: Leere API-Antwort")
        return "", False
    return result_text, True


def _parse_with_retry(client, parts, result_text, object_id, label=""):
    """Parse API response, retry once on failure. Returns parsed dict."""
    parsed, parse_log = parse_api_response(result_text, object_id)
    result_json = _as_result(parsed, result_text)
    prefix = f"  {label} " if label else "  "
    for msg in parse_log:
        print(f"{prefix}{msg}")

    # A salvaged result is incomplete, so it gets the retry as well — but it
    # stays the answer if the retry does not return at least as many pages.
    if "raw" in result_json or "salvage" in result_json:
        print(f"{prefix}RETRY: Erneuter Versuch mit JSON-Hinweis...")
        retry_parts = list(parts) + ["Respond with valid JSON only, no markdown fences."]
        retry_text, ok = _call_api(client, retry_parts, object_id, label)
        if ok and retry_text:
            retry_parsed, retry_log = parse_api_response(retry_text, object_id)
            retry_json = _as_result(retry_parsed, retry_text)
            for msg in retry_log:
                print(f"{prefix}RETRY: {msg}")
            if len(retry_json.get("pages", [])) >= len(result_json.get("pages", [])):
                result_json = retry_json

    return result_json


def _genai():
    """The provider's library, loaded with the first call so that a listing works without it."""
    from google import genai
    return genai


def image_part(data: bytes):
    return _genai().types.Part.from_bytes(data=data, mime_type="image/jpeg")


def _request_parts(images: list[tuple[str, bytes]], prompt: str) -> list:
    """Scans with their names, then the prompt."""
    parts = []
    for name, data in images:
        parts.append(image_part(data))
        parts.append(f"[{name}]")
    parts.append(
        f"{prompt} Gib zu jedem Scan genau ein Seitenobjekt aus, auch zu leeren Seiten, und "
        'nenne darin im Feld "image" den Namen des Scans, wie er hinter dem Bild steht.'
    )
    return parts


def _unanswered(images: list[tuple[str, bytes]], reason: str) -> list[dict]:
    return [untranscribed_placeholder(_scan_number(name), reason) for name, _ in images]


def _complete(result: dict, images: list[tuple[str, bytes]]) -> dict:
    """Assign the pages of one answer and add a placeholder for every scan without one."""
    scans = [_scan_number(name) for name, _ in images]
    broken_off = "salvage" in result
    pages, unclear = assign_pages(result["pages"], scans, broken_off)
    answered = {p["page"] for p in pages}
    reason = "Modellantwort abgebrochen." if broken_off else "Das Modell hat zu diesem Scan nichts geantwortet."
    missing = [image for image in images if _scan_number(image[0]) not in answered]
    result["pages"] = [p for p in pages if p["page"] is not None]
    if surplus := [p for p in pages if p["page"] is None]:
        result["unassigned_pages"] = surplus
    result["pages"] = sorted(result["pages"] + _unanswered(missing, reason), key=lambda p: p["page"])
    if unclear:
        result["assignment_unclear"] = True
    return result


def _transcribe_single_call(client, images, group_prompt, context, object_id):
    """Transcribe all images in one API call. Returns the result dict or None."""
    prompt = (
        f"{group_prompt}\n\n{context}\n\n"
        f"Transkribiere die folgenden {len(images)} Faksimile-Scans."
    )
    parts = _request_parts(images, prompt)
    result_text, ok = _call_api(client, parts, object_id)
    if not ok:
        return None
    result = _parse_with_retry(client, parts, result_text, object_id)
    return result if "raw" in result else _complete(result, images)


def _transcribe_part(client, images, group_prompt, context, object_id, total, label, sub_size=5, delay=0):
    """Transcribe consecutive scans of a long object. Returns a result dict, never None.

    What an unreadable or broken answer lacks is asked for once more in parts of
    sub_size scans; what is then still missing becomes a placeholder.
    """
    first, last = _scan_number(images[0][0]), _scan_number(images[-1][0])
    blank_hint = (
        " WICHTIG: Viele Seiten koennen leer sein (Rueckseiten, leere Blaetter). "
        "Leere Seiten als {\"page\": N, \"transcription\": \"\", "
        "\"notes\": \"Leerseite.\", \"type\": \"blank\"} ausgeben."
    ) if total > 30 else ""
    prompt = (
        f"{group_prompt}\n\n{context}\n\n"
        f"Transkribiere die folgenden {len(images)} Faksimile-Scans. "
        f"Dies sind die Seiten {first} bis {last} von insgesamt {total} Seiten. "
        f"Nummeriere die Seiten entsprechend (page: {first}, {first + 1}, ...).{blank_hint}"
    )
    parts = _request_parts(images, prompt)
    text, ok = _call_api(client, parts, object_id, label)
    if not ok:
        return {"pages": _unanswered(images, "API-Aufruf fehlgeschlagen.")}
    result = _parse_with_retry(client, parts, text, object_id, label)
    if "raw" in result:
        result = {"pages": [], "salvage": {"pages_recovered": 0}}
    broken_off = "salvage" in result
    _complete(result, images)
    if not broken_off or not sub_size or len(images) <= sub_size:
        return result
    open_scans = {p["page"] for p in result["pages"] if is_untranscribed(p)}
    rest = [image for image in images if _scan_number(image[0]) in open_scans]
    if not rest:
        return result
    print(f"  {label} WARNUNG: {len(rest)} Scans fehlen, versuche sie zu je {sub_size}")
    result["pages"] = [p for p in result["pages"] if not is_untranscribed(p)]
    for i in range(0, len(rest), sub_size):
        time.sleep(delay)
        some = rest[i:i + sub_size]
        sub_label = f"[Sub {_scan_number(some[0][0])}-{_scan_number(some[-1][0])}]"
        part = _transcribe_part(client, some, group_prompt, context, object_id, total, sub_label, sub_size=0)
        _merge(result, part)
    return result


def _merge(whole: dict, part: dict) -> None:
    whole["pages"] = sorted([*whole["pages"], *part["pages"]], key=lambda p: p["page"])
    if part.get("unassigned_pages"):
        whole.setdefault("unassigned_pages", []).extend(part["unassigned_pages"])
    if part.get("assignment_unclear"):
        whole["assignment_unclear"] = True


def _transcribe_chunked(client, images, group_prompt, context, object_id, chunk_size, delay):
    """Transcribe the images in chunks and merge the results."""
    chunks = [images[i:i + chunk_size] for i in range(0, len(images), chunk_size)]
    print(f"  CHUNKED: {len(images)} Bilder in {len(chunks)} Chunks a max. {chunk_size}")
    merged = {"pages": []}
    levels, notes = [], []
    for i, chunk in enumerate(chunks, 1):
        span = f"S.{_scan_number(chunk[0][0])}-{_scan_number(chunk[-1][0])}"
        label = f"[Chunk {i}/{len(chunks)}, {span}]"
        part = _transcribe_part(
            client, chunk, group_prompt, context, object_id, len(images), label, delay=delay
        )
        _merge(merged, part)
        read = sum(not is_untranscribed(p) for p in part["pages"])
        print(f"  {label} -> {read}/{len(chunk)} Seiten transkribiert")
        levels.append(part.get("confidence") if read == len(chunk) else "low")
        if part.get("confidence_notes"):
            notes.append(f"{span}: {part['confidence_notes']}")
        if i < len(chunks):
            time.sleep(delay)
    # The worst chunk counts for the object.
    merged["confidence"] = next((c for c in ("low", "medium", "high") if c in levels), "")
    merged["confidence_notes"] = "; ".join(notes)
    return merged


def make_client():
    # Per-request timeout (ms): without it a stalled image call hangs the whole batch
    genai = _genai()
    return genai.Client(api_key=GOOGLE_API_KEY, http_options=genai.types.HttpOptions(timeout=120_000))


def transcribe_once(object_id: str, collection: str, model: str, max_images: int = 0) -> dict | None:
    """Independent reading by a comparison model, in one call and without storing it."""
    group, context, _ = resolve_context(object_id, collection)
    try:
        images = load_images(object_id, collection, max_images)
    except FileNotFoundError as e:
        print(f"  FEHLER: {e}")
        return None
    prompt = (
        f"{GROUP_PROMPTS[group]}\n\n{context}\n\n"
        f"Transkribiere die folgenden {len(images)} Faksimile-Scans."
    )
    text, ok = _call_api(make_client(), _request_parts(images, prompt), object_id, model=model)
    if not ok:
        return None
    parsed, log = parse_api_response(text, object_id)
    for msg in log:
        print(f"  {msg}")
    result = _as_result(parsed, text)
    return result if "raw" in result else _complete(result, images)


# --- Transcription ---

MISSING_SCAN = "Scan fehlt im Bild-Backup."


def _image_folder(object_id: str, collection: str) -> Path:
    return BACKUP_ROOT / COLLECTIONS[collection]["subdir"] / object_id / "images"


def _is_open(page: dict, folder: Path) -> bool:
    """True for a page a new run can fill: a missing scan counts once it is in the backup."""
    if not is_untranscribed(page):
        return False
    return MISSING_SCAN not in page["notes"] or (folder / f"IMG_{page['page']}.jpg").exists()


def is_incomplete(stored: dict) -> bool:
    """True if the stored result lacks text for some scan or may have it beside the wrong one."""
    result = stored.get("result") or {}
    pages = result.get("pages") or []
    folder = _image_folder(stored["object_id"], stored["collection"])
    return (
        "raw" in result or not pages
        or len(pages) < len((stored.get("metadata") or {}).get("images") or [])
        or any(_is_open(p, folder) for p in pages)
        or bool(find_unassigned_pages(result))
    )


def is_protected(stored: dict) -> bool:
    return has_human_work(stored) or bool(stored.get("review"))


def reason_to_skip(stored: dict | None, force: bool, incomplete: bool) -> str:
    """Why an object with this stored result is not transcribed, or ''."""
    if stored is None:
        return ""
    if not force and not (incomplete and is_incomplete(stored)):
        return "übersprungen"
    if is_protected(stored):
        return "geschützt: korrigiert, geprüft oder mit Rückfrage"
    return ""


def transcribe_object(
    object_id: str,
    collection: str,
    max_images: int = 0,
    chunk_size: int = CHUNK_SIZE,
    chunk_delay: float = BATCH_DELAY,
) -> bool | None:
    """Transcribe one object and store the result, unless a stored one has more text.

    Returns success, or None for an object left alone because somebody has checked it.

    The caller chooses with reason_to_skip() before the first object of a batch.
    Someone may correct or approve in the meantime, so human work is looked for
    again before the paid call and before the write.
    """
    results_dir = results_dir_for(collection)
    previous = find_result_file(results_dir, object_id)
    raw = previous.read_bytes() if previous else None
    stored = json.loads(raw) if previous else None
    if stored and is_protected(stored):
        print("  ausgelassen: inzwischen korrigiert, geprüft oder mit Rückfrage")
        return None

    group, context, _ = resolve_context(object_id, collection)
    group_letter, group_label = GROUP_LABELS.get(group, ("?", group))
    try:
        images = load_images(object_id, collection, max_images)
    except FileNotFoundError as e:
        print(f"  FEHLER: {e}")
        return False
    print(f"  {len(images)} Bilder, Gruppe {group_letter}:{group_label}")

    # An object prompt replaces the prompt of the group.
    group_prompt = load_object_prompt(object_id)
    if group_prompt:
        print(f"  Objekt-Prompt: prompts/objects/{object_id}.md")
    else:
        group_prompt = GROUP_PROMPTS[group]

    client = make_client()
    if len(images) <= chunk_size:
        result = _transcribe_single_call(client, images, group_prompt, context, object_id)
    else:
        result = _transcribe_chunked(
            client, images, group_prompt, context, object_id, chunk_size, chunk_delay
        )
    if result is None:
        return False

    # Every scan of the object gets a page, also one that was not sent.
    backup_meta = load_backup_metadata(object_id, collection)
    gams_images = [img["url"].replace("http://", "https://") for img in backup_meta.get("images", [])]
    folder = _image_folder(object_id, collection)
    on_disk = {_scan_number(p.name) for p in folder.glob("IMG_*.jpg")}
    total = max(len(gams_images), *on_disk)
    if "raw" not in result:
        known = {p["page"] for p in result["pages"]}
        for n in sorted(set(range(1, total + 1)) - known):
            result["pages"].append(untranscribed_placeholder(
                n, "nicht gesendet (--max-images)." if n in on_disk else MISSING_SCAN))
        result["pages"].sort(key=lambda p: p["page"])

    read = _read_pages(result)
    if not read and stored:
        print("  FEHLER: kein Text erhalten, das gespeicherte Ergebnis bleibt")
        return False
    if not read and "raw" not in result:
        print("  FEHLER: kein Text erhalten, nichts gespeichert")
        return False
    if stored and read < _read_pages(stored.get("result") or {}):
        print("  FEHLER: weniger Seiten gelesen als im gespeicherten Ergebnis, das bleibt")
        return False

    enriched = {
        "object_id": object_id,
        "collection": collection,
        "group": group,
        "model": MODEL,
        "transcribed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "metadata": {
            "title": backup_meta.get("title", ""),
            "signature": backup_meta.get("signature", ""),
            "language": backup_meta.get("language", ""),
            "images": gams_images,
            "input_image_count_total": len(on_disk),
            # Ingest-/Provenienz-Metadaten (leer fuer regulaere GAMS-Objekte)
            "provenance": backup_meta.get("provenance", {}),
        },
        "context": context,
        "result": result,
    }
    signals = compute_signals(result, enriched["metadata"], total)
    enriched["quality_signals"] = signals
    out_path = results_dir / f"{object_id}_{MODEL}.json"
    if previous and previous.read_bytes() != raw:
        print("  FEHLER: das gespeicherte Ergebnis wurde während des Laufs geändert und bleibt")
        return False
    write_json(out_path, enriched, backup=True, unless_changed_from=raw if out_path == previous else None)
    review = " [REVIEW]" if signals["needs_review"] else ""
    print(f"  -> {result.get('confidence', '?')}{review} -- {out_path.name}")
    return "raw" not in result


def _read_pages(result: dict) -> int:
    return sum(
        not is_untranscribed(p) and not (p.get("notes") or "").startswith(UNANSWERED_NOTE)
        for p in result.get("pages") or []
    )


# --- Batch ---

def run_batch(
    objects: list[dict],
    delay: float = BATCH_DELAY,
    max_images: int = 0,
    chunk_size: int = CHUNK_SIZE,
) -> tuple[int, int]:
    """Transcribe multiple objects with rate limiting. Returns (done, failed)."""
    done = failed = 0
    for i, obj in enumerate(objects, 1):
        print(f"[{i}/{len(objects)}] {obj['object_id']} ({obj['collection']})")
        try:
            success = transcribe_object(
                obj["object_id"], obj["collection"], max_images, chunk_size, delay
            )
        except ApiRefusedError:
            print("  ABBRUCH: Schlüssel oder Modell abgelehnt, weitere Aufrufe hätten dasselbe Ergebnis")
            return done, len(objects) - done
        except Exception as e:
            print(f"  FEHLER (unbehandelt): {e}")
            success = False
        if success:
            done += 1
            if i < len(objects):
                time.sleep(delay)
        elif success is not None:
            failed += 1
    return done, failed


def list_stored_objects(collection: str) -> list[dict]:
    """Objects of a collection as they stand in results/, for a listing without the backup."""
    paths = list_result_files(RESULTS_BASE / collection)
    return [{"object_id": p.name.split("_")[0] + "_" + p.name.split("_")[1], "collection": collection} for p in paths]


# --- CLI ---

def main():
    parser = argparse.ArgumentParser(
        description="SZD-HTR: Transkription von Nachlassfaksimiles",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Beispiele:
  %(prog)s o_szd.161 --collection lebensdokumente   # Einzelnes Objekt
  %(prog)s --collection lebensdokumente              # Ganze Sammlung
  %(prog)s --collection werke --group korrekturfahne  # Nach Gruppe filtern
  %(prog)s --all --dry-run                            # Alle auflisten
  %(prog)s --all --limit 10                           # Die ersten 10 offenen Objekte
  %(prog)s --all --incomplete --dry-run               # Kandidaten fuer einen Neulauf
""",
    )
    parser.add_argument("object_id", nargs="?", help="Object-ID (z.B. o_szd.161)")
    parser.add_argument("--collection", "-c", choices=list(COLLECTIONS.keys()),
                        help="Sammlung")
    parser.add_argument("--all", "-a", action="store_true",
                        help="Alle Sammlungen")
    parser.add_argument("--group", "-g", choices=list(GROUP_PROMPTS.keys()),
                        help="Nur Objekte dieser Prompt-Gruppe")
    parser.add_argument("--limit", "-n", type=int, default=0,
                        help="Max. Anzahl Objekte")
    parser.add_argument("--max-images", type=int, default=0,
                        help="Max. Bilder pro Objekt (0=alle)")
    parser.add_argument("--chunk-size", type=int, default=CHUNK_SIZE,
                        help=f"Max. Bilder pro API-Call (Default: {CHUNK_SIZE})")
    parser.add_argument("--delay", type=float, default=BATCH_DELAY,
                        help=f"Sekunden zwischen API-Calls (Default: {BATCH_DELAY})")
    parser.add_argument("--force", "-f", action="store_true",
                        help="Auch vollständig transkribierte Objekte neu lesen. Korrigierte und geprüfte bleiben")
    parser.add_argument("--incomplete", action="store_true",
                        help="Objekte mit fehlendem Text oder unklarer Seitenzuordnung neu lesen")
    parser.add_argument("--dry-run", action="store_true",
                        help="Nur auflisten, nicht transkribieren")
    args = parser.parse_args()

    # Validate arguments
    if args.object_id and not args.collection:
        parser.error("--collection ist erforderlich wenn ein object_id angegeben wird")
    if not args.object_id and not args.collection and not args.all:
        parser.error("Entweder object_id, --collection oder --all angeben")
    if not args.dry_run:
        missing = [name for name, value in (("GOOGLE_API_KEY", GOOGLE_API_KEY), ("HTR_MODEL", MODEL)) if not value]
        if missing:
            sys.exit(f"FEHLER: {' und '.join(missing)} nicht gesetzt, siehe .env.example.")

    if args.object_id:
        objects = [{"object_id": args.object_id, "collection": args.collection}]
    else:
        objects = []
        for col in COLLECTIONS if args.all else [args.collection]:
            try:
                objects += discover_objects(col)
            except FileNotFoundError as e:
                if not args.dry_run:
                    sys.exit(f"FEHLER: {e}")
                print(f"{e} Liste aus results/{col}.")
                objects += list_stored_objects(col)

    # Filters come before the limit, so that a second run with --limit goes on.
    selected, skipped = [], {}
    for obj in objects:
        path = find_result_file(RESULTS_BASE / obj["collection"], obj["object_id"])
        obj["group"] = resolve_context(obj["object_id"], obj["collection"])[0]
        if args.group and obj["group"] != args.group:
            continue
        reason = reason_to_skip(read_json(path) if path else None, args.force, args.incomplete)
        if reason:
            skipped[reason] = skipped.get(reason, 0) + 1
        if not reason or (args.dry_run and not args.incomplete and not args.force):
            selected.append({**obj, "state": reason or "offen"})
    if args.limit:
        selected = selected[:args.limit]

    if args.dry_run:
        for obj in selected:
            letter, label = GROUP_LABELS.get(obj["group"], ("?", obj["group"]))
            state = "transkribiert" if obj["state"] == "übersprungen" else obj["state"]
            print(f"{obj['object_id']:20s} {obj['collection']:16s} {letter}:{label:20s} {state}")
        if args.object_id:
            print(f"\n{resolve_context(args.object_id, args.collection)[1]}")
        print(f"\n{len(selected)} Objekte")
    else:
        print(f"Starte Batch: {len(selected)} Objekte, Delay {args.delay}s, Modell {MODEL}")
        done, failed = run_batch(selected, args.delay, args.max_images, args.chunk_size)
        print(f"Fertig: {done} transkribiert, {failed} fehlgeschlagen")
    for reason, count in skipped.items():
        if not args.dry_run or reason != "übersprungen":
            print(f"  {count} {reason}")
    if not args.dry_run and failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
