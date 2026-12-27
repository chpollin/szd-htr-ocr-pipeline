"""Check the software version independently of the schema and data versions."""

import json
from pathlib import Path


def test_release_metadata(repo_root: Path) -> None:
    version = json.loads((repo_root / "codemeta.json").read_text(encoding="utf-8"))[
        "version"
    ]
    citation = (repo_root / "CITATION.cff").read_text(encoding="utf-8")
    assert [line for line in citation.splitlines() if line.startswith("version:")] == [
        f"version: {version}"
    ]
    label = f"{version} (pre-release, reviewed)"
    assert f"Version {label}." in (repo_root / "README.md").read_text(encoding="utf-8")
    assert (
        f"## {label}"
        in (repo_root / "CHANGELOG.md").read_text(encoding="utf-8").splitlines()
    )
