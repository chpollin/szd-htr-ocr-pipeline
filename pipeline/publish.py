"""Bring everything derived from results/ up to date before a commit.

Rebuilds the data of the public viewer and renews the exports whose text or
status no longer matches the result files. Creates no export for an object that
has none. In the result files it changes one thing only: a check that git has
joined with a correction from another computer is marked as corrected since.

Usage:
  python pipeline/publish.py
"""

import subprocess
import sys
from pathlib import Path

from config import COLLECTIONS, RESULTS_BASE
from result_files import list_result_files, mark_merged_correction, read_json, write_json

# In this order, because METS links the PAGE XML and TEI is made from Page-JSON.
STEPS = (
    ("build_viewer_data.py",),
    ("export_page_json.py", "--all"),
    ("export_pagexml.py", "--all"),
    ("export_mets.py", "--all"),
    ("export_tei.py", "--all"),
    ("export_tei.py", "--all", "--enrich-markers"),
)


def _stamps() -> dict[Path, int]:
    """Time of the last change of every result file."""
    paths = [p for c in COLLECTIONS for p in list_result_files(RESULTS_BASE / c)]
    return {path: path.stat().st_mtime_ns for path in paths}


def _mark_merged_corrections() -> None:
    for path in _stamps():
        raw = path.read_bytes()
        if b'"text_fingerprint"' not in raw:
            continue
        result = read_json(path)
        if mark_merged_correction(result):
            write_json(path, result, unless_changed_from=raw)
            print(f"{result['object_id']}: geprüft und an einem anderen Rechner korrigiert, als danach korrigiert vermerkt")


def main() -> int:
    _mark_merged_corrections()
    before = _stamps()
    for script, *options in STEPS:
        print(f"== {' '.join([script, *options])}", flush=True)
        code = subprocess.run([sys.executable, str(Path(__file__).parent / script), *options]).returncode
        if code:
            print(f"\n{script} ist fehlgeschlagen. Bitte noch nichts committen.", file=sys.stderr)
            return code
    if _stamps() != before:
        print("\nWährend des Laufs wurde ein Ergebnis geändert. Bitte noch einmal starten.", file=sys.stderr)
        return 1
    print("\nViewer-Daten und Exporte sind auf dem Stand der Ergebnisse.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
