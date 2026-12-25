"""Recompute quality_signals on all existing result JSONs.

Use after changing thresholds or removing signals in quality_signals.py.
Preserves review, edit_history, and all other fields — only overwrites
the quality_signals block.

Usage:
    python pipeline/backfill_quality_signals.py              # run
    python pipeline/backfill_quality_signals.py --dry-run    # preview
    python pipeline/backfill_quality_signals.py --new-reason page_assignment_unclear
        # nur Objekte, die diesen Prüfgrund neu bekommen. Eine neue Version der
        # Signale schreibt sonst jede Datei neu, auch die korrigierten, deren
        # Signale den Maschinenstand festhalten.
"""

import argparse
import json
from pathlib import Path

from config import COLLECTIONS
from quality_signals import compute_signals
from result_files import list_result_files, write_json

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def _machine_text(result: dict) -> dict:
    """The result as the model gave it: the signals describe that text, not the correction."""
    pages = [{**p, "transcription": p.get("transcription_llm", p.get("transcription", ""))} for p in result.get("pages", [])]
    return {**result, "pages": pages}


def main():
    parser = argparse.ArgumentParser(description="Recompute quality_signals on all results.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--new-reason", help="Nur Objekte schreiben, die diesen Prüfgrund neu bekommen")
    args = parser.parse_args()

    total = 0
    changed = 0
    removed_low_dwr = 0

    for col in COLLECTIONS:
        col_dir = RESULTS_DIR / col
        if not col_dir.exists():
            continue
        for f in list_result_files(col_dir):
            try:
                raw = f.read_bytes()
                data = json.loads(raw)
            except (json.JSONDecodeError, OSError) as error:
                print(f"  NICHT LESBAR: {f.name}: {error}")
                continue

            old_qs = data.get("quality_signals", {})
            if not old_qs:
                continue

            result = data.get("result", {})
            meta = data.get("metadata", {})
            input_images = old_qs.get("input_images", len(result.get("pages", [])))

            new_qs = compute_signals(_machine_text(result), meta, input_images)
            old_reasons = set(old_qs.get("needs_review_reasons", []))
            new_reasons = set(new_qs.get("needs_review_reasons", []))

            # Check if anything changed: reasons, needs_review, or stale fields
            has_stale = "dwr_score" in old_qs or old_qs.get("version") != new_qs["version"]
            reasons_changed = old_qs.get("needs_review") != new_qs["needs_review"] or old_reasons != new_reasons

            if args.new_reason:
                write = args.new_reason in new_reasons - old_reasons
            else:
                write = reasons_changed or has_stale
            if write:
                if "low_dwr" in old_reasons and "low_dwr" not in new_reasons:
                    removed_low_dwr += 1

                if not args.dry_run:
                    data["quality_signals"] = new_qs
                    write_json(f, data, unless_changed_from=raw)
                changed += 1

            total += 1

    mode = "DRY RUN: " if args.dry_run else ""
    print(f"{mode}Scanned {total} files, {changed} changed.")
    print(f"  low_dwr removed from needs_review: {removed_low_dwr}")
    print("  Run build_viewer_data.py to update frontend.")


if __name__ == "__main__":
    main()
