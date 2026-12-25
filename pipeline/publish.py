"""Bring everything derived from results/ up to date before a commit.

Rebuilds the data of the public viewer and renews the exports whose text or
status no longer matches the result files. Changes nothing in the result files
themselves and creates no export for an object that has none.

Usage:
  python pipeline/publish.py
"""

import subprocess
import sys
from pathlib import Path

# In this order, because METS links the PAGE XML and TEI is made from Page-JSON.
STEPS = (
    ("build_viewer_data.py",),
    ("export_page_json.py", "--all"),
    ("export_pagexml.py", "--all"),
    ("export_mets.py", "--all"),
    ("export_tei.py", "--all"),
    ("export_tei.py", "--all", "--enrich-markers"),
)


def main() -> int:
    for script, *options in STEPS:
        print(f"== {' '.join([script, *options])}", flush=True)
        code = subprocess.run([sys.executable, str(Path(__file__).parent / script), *options]).returncode
        if code:
            print(f"\n{script} ist fehlgeschlagen. Bitte noch nichts committen.", file=sys.stderr)
            return code
    print("\nViewer-Daten und Exporte sind auf dem Stand der Ergebnisse.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
