"""Access to the result files under results/, shared by every script that reads or writes them.

One object may have results of several models. Which of them holds the text of
the project is decided here and nowhere else, so that a change of the
transcription model neither empties the catalogue nor hides a human correction.
"""

import hashlib
import json
import os
import re
import shutil
import time
from pathlib import Path

from config import MODEL, STORED_MODELS

_RESULT_NAME = re.compile(r"(o_szd\.[0-9A-Za-z.-]+?)_(.+)\.json")
HUMAN_STATUSES = frozenset({"approved", "gt_verified"})


def primary_models() -> list[str]:
    """Models whose results count as the text of an object, the configured one first.

    Results of comparison models (Pro for the ground-truth drafts) are not listed
    and never appear in the viewer.
    """
    return list(dict.fromkeys(m for m in (MODEL, *STORED_MODELS) if m))


def has_human_work(result: dict) -> bool:
    """True if a person has corrected, approved or annotated this result."""
    if (result.get("review") or {}).get("status") in HUMAN_STATUSES or result.get("consult"):
        return True
    pages = (result.get("result") or {}).get("pages") or []
    return any(e.get("source") == "human" for p in pages for e in p.get("edit_history") or [])


def find_result_file(folder: Path, object_id: str) -> Path | None:
    """The result file that holds the text of an object, or None.

    Human work outranks a newer model run.
    """
    paths = [folder / f"{object_id}_{model}.json" for model in primary_models()]
    paths = [p for p in paths if p.exists()]
    if len(paths) > 1:
        for path in paths:
            if has_human_work(read_json(path)):
                return path
    return paths[0] if paths else None


def list_result_files(folder: Path) -> list[Path]:
    """The result file of every object of a collection, sorted by name."""
    models = set(primary_models())
    object_ids = {
        m[1] for p in folder.glob("o_szd.*.json")
        if (m := _RESULT_NAME.fullmatch(p.name)) and m[2] in models
    }
    return sorted(find_result_file(folder, object_id) for object_id in object_ids)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict, *, backup: bool = False, unless_changed_from: bytes | None = None) -> None:
    """Replace a JSON file in one step, so that a write that breaks off leaves the old file.

    With unless_changed_from the file must still hold these bytes; otherwise
    another process has written since it was read, and FileChangedError is raised.
    """
    temporary = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
        if unless_changed_from is not None and path.read_bytes() != unless_changed_from:
            raise FileChangedError(path.name)
        if backup and path.exists():
            shutil.copy2(path, path.with_suffix(".json.bak"))
        _replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _replace(temporary: Path, path: Path) -> None:
    """Windows refuses the replacement while another process is reading the file."""
    for _ in range(10):
        try:
            return os.replace(temporary, path)
        except PermissionError:
            time.sleep(0.1)
    os.replace(temporary, path)


class FileChangedError(Exception):
    """Another process has changed the file between reading and writing."""


def revision(result: dict) -> str:
    """Fingerprint of everything a reviewer sees and judges: page texts, notes and review block.

    It replaces review.reviewed_at as the mark of a state, because a script or a
    git pull can change a text without touching that time.
    """
    pages = (result.get("result") or {}).get("pages") or []
    state = [
        [[p.get("page"), p.get("transcription") or "", p.get("notes") or ""] for p in pages],
        result.get("review"),
    ]
    raw = json.dumps(state, ensure_ascii=True, sort_keys=True).encode("ascii")
    return hashlib.sha256(raw).hexdigest()[:16]


def text_fingerprint(result: dict) -> str:
    """Fingerprint of the page texts alone, stored with a check as the text it covers."""
    texts = [p.get("transcription") or "" for p in (result.get("result") or {}).get("pages") or []]
    return hashlib.sha256(json.dumps(texts).encode("ascii")).hexdigest()[:16]


def mark_corrected(review: dict, pages: list[int], time: str) -> None:
    """Note in a review block that pages were corrected after the check.

    The status keeps name and time. A ground truth falls back to approved, because
    nobody has confirmed the new text character by character.
    """
    review["edited_pages"] = sorted({*(review.get("edited_pages") or []), *pages})
    review["corrected_at"] = time
    if review.get("status") == "gt_verified":
        review["status"] = "approved"
        review["previous_status"] = "gt_verified"


def mark_merged_correction(result: dict) -> bool:
    """Mark a check that git has joined with a correction made on another computer.

    git merges both without a conflict, because they stand in different places of
    the file. The result would claim a check of a text the reviewer has never seen.
    """
    review = result.get("review") or {}
    covered = review.get("text_fingerprint")
    other_text = bool(covered) and covered != text_fingerprint(result)
    # The status of one side beside the mark of the other.
    lapsed = review.get("status") == "gt_verified" and "corrected_at" in review
    if not other_text and not lapsed:
        return False
    before = dict(review)
    edits = [
        (p.get("page") or i, e.get("edited_at") or "")
        for i, p in enumerate(result["result"]["pages"], 1) for e in p.get("edit_history") or []
    ]
    # A correction made before the check counts from the check on, which did not see it.
    last = max([time for _, time in edits] + [review.get("reviewed_at") or ""])
    mark_corrected(review, [page for page, _ in edits], review.get("corrected_at") or last)
    return review != before


def open_queries(result: dict) -> int:
    """Number of queries to an expert that nobody has settled yet."""
    return sum(1 for q in result.get("consult") or [] if not q.get("resolved_at"))


def pages_without_open_query(result: dict) -> list[dict]:
    """The pages whose text can serve as a reference, because no passage waits for an answer."""
    waiting = {q["page_position"] for q in result.get("consult") or [] if not q.get("resolved_at")}
    pages = (result.get("result") or {}).get("pages") or []
    return [page for position, page in enumerate(pages, 1) if position not in waiting]
