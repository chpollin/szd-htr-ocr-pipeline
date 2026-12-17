"""The public viewer renders the README only; knowledge/ is never served as pages."""

import json
from pathlib import Path

from build_viewer_data import REPO_BLOB, build_about

DOCS = Path(__file__).resolve().parents[1] / "docs"


def test_about_holds_readme_and_links_repository_files(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text(
        "# T\n\n[plan](knowledge/plan.md) [web](https://example.org/a) [tiers](#tiers)\n",
        encoding="utf-8",
    )
    out = tmp_path / "about.json"
    build_about(readme, out)
    data = json.loads(out.read_text(encoding="utf-8"))
    assert set(data) == {"html"}
    assert f'href="{REPO_BLOB}knowledge/plan.md"' in data["html"]
    assert 'href="https://example.org/a"' in data["html"]
    # In the hash-routed viewer an in-page anchor would leave the page.
    assert f'href="{REPO_BLOB}README.md#tiers"' in data["html"]


def test_published_data_contains_no_knowledge_documents():
    assert not (DOCS / "data" / "knowledge.json").exists()
    assert set(json.loads((DOCS / "data" / "about.json").read_text(encoding="utf-8"))) == {"html"}
