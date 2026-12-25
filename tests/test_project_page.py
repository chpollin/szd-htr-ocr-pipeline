"""The project page is part of index.html; knowledge/ and the README stay on GitHub."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO_LINK = r'href="https://github.com/chpollin/szd-htr-ocr-pipeline/(?:blob|tree)/main/([^"#]+)'


def test_links_to_repository_files_lead_somewhere():
    linked = re.findall(REPO_LINK, (ROOT / "docs/index.html").read_text(encoding="utf-8"))
    assert linked
    assert [path for path in linked if not (ROOT / path).exists()] == []


def test_published_data_holds_the_collections_only():
    assert {p.name for p in (ROOT / "docs/data").iterdir()} == {
        f"{name}.json" for name in ("aufsatzablage", "autographen", "korrespondenzen", "lebensdokumente", "werke")
    }
