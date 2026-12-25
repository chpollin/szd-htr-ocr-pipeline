"""Normalisation and command line of pipeline/evaluate.py."""

import json
import os
import subprocess
import sys
from pathlib import Path

from evaluate import normalize_text

PIPELINE = Path(__file__).resolve().parent.parent / "pipeline"


def test_rotation_labels_are_removed_and_their_text_is_kept():
    assert normalize_text("Text [quer: Nachsatz] [kopf: Gruss]") == "Text Nachsatz Gruss"


def test_command_line_prints_the_rates(tmp_path):
    result = tmp_path / "result.json"
    result.write_text(json.dumps({"result": {"pages": [{"transcription": "Haus"}]}}), encoding="utf-8")
    reference = tmp_path / "reference.txt"
    reference.write_text("Maus", encoding="utf-8")
    run = subprocess.run(
        [sys.executable, str(PIPELINE / "evaluate.py"), str(result), str(reference)],
        capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    assert run.returncode == 0, run.stderr
    assert "25.00%" in run.stdout
