"""UTF-8 mojibake regression guard (Befund 7, issue-review-fehlersammlung.md).

Guards against double-encoded UTF-8 sequences (UTF-8 read as Windows-1252 and
re-encoded as UTF-8, e.g. 'Ã¶', 'Ã¤', 'Ã¼', 'ÃŸ', 'â€ž') in active result text
fields (`transcription`, `notes`, `transcription_llm`). `edit_history` is
intentionally excluded because historical repair entries (e.g. o_szd.2224)
preserve the corrupted intermediate state for provenance.
"""

import json
import re
from pathlib import Path

import pytest

# UTF-8 2-byte lead 0xC3 followed by Latin-1 continuation (0x80-0xBF) or its
# Windows-1252 mapping for 0x80-0x9F (e.g. ß -> 0xC3 0x9F -> 'ÃŸ', Ä -> 'Ã„',
# Ö -> 'Ã–', Ü -> 'Ãœ'), plus 3-byte punctuation lead 0xE2 0x80 -> 'â€'.
MOJIBAKE_RE = re.compile(r"Ã[\x80-\xbfŸ„–œ€‚ƒ…†‡ˆ‰Š‹ŒŽ‘’“”•—˜™š›ž]|â€")
CHECKED_FIELDS = ("transcription", "notes", "transcription_llm")


def find_mojibake_in_text(text: str) -> str | None:
    """Return a short snippet around the first mojibake match, or None."""
    if not text:
        return None
    m = MOJIBAKE_RE.search(text)
    if not m:
        return None
    start = max(0, m.start() - 12)
    end = min(len(text), m.end() + 12)
    return text[start:end]


@pytest.mark.parametrize(
    "bad",
    [
        "Ã¶sterreichischen",
        "nÃ¤chsten",
        "unverbrÃ¼chlich",
        "StraÃŸe",
        "â€žZitatâ€œ",
        "Anâ€™on",
    ],
)
def test_mojibake_detector_catches_double_encoded_utf8(bad):
    assert find_mojibake_in_text(bad) is not None


@pytest.mark.parametrize(
    "good",
    [
        "SÃO PAULO",
        "Österreich, Ärger, Übung, Straße",
        "„Zitat“ und ’Apostroph’",
        "Ação em São Paulo",
    ],
)
def test_mojibake_detector_allows_valid_text(good):
    assert find_mojibake_in_text(good) is None


def test_no_mojibake_in_results(repo_root: Path):
    """All result JSONs under results/ are free of UTF-8 mojibake in active fields."""
    results_dir = repo_root / "results"
    assert results_dir.is_dir()

    hits = []
    for path in sorted(results_dir.rglob("*.json")):
        raw = path.read_text(encoding="utf-8")
        # Fast pre-filter before JSON parsing
        if not MOJIBAKE_RE.search(raw):
            continue
        data = json.loads(raw)
        pages = (data.get("result") or {}).get("pages") or []
        for idx, page in enumerate(pages, 1):
            for field in CHECKED_FIELDS:
                snippet = find_mojibake_in_text(page.get(field) or "")
                if snippet is not None:
                    rel = path.relative_to(repo_root)
                    hits.append(f"{rel} page_pos={idx} {field}: {snippet!r}")

    assert not hits, f"UTF-8 mojibake detected in {len(hits)} place(s):\n" + "\n".join(hits[:20])
