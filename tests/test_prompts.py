"""The transcription prompts must not contradict knowledge/transcription-guidelines.md."""

from pathlib import Path

PROMPTS = Path(__file__).resolve().parent.parent / "pipeline" / "prompts"
LINES = [
    (path.name, line)
    for path in [PROMPTS / "system.md", *PROMPTS.glob("group_*.md"), *PROMPTS.glob("objects/*.md")]
    for line in path.read_text(encoding="utf-8").splitlines()
]


def test_no_prompt_asks_to_expand_abbreviations():
    """Guidelines 2.2: abbreviations stay as they stand on the sheet."""
    found = [(name, line) for name, line in LINES if "auflösen" in line]
    assert {name for name, _ in found} == {"group_a_handschrift.md", "group_i_korrespondenz.md"}
    assert all("nicht auflösen" in line for _, line in found), found


def test_stamps_and_annotations_go_into_the_text():
    """Guidelines 3.5 and 4.2: neither is left to the page note."""
    assert not [(n, l) for n, l in LINES if "nicht im Transkriptionstext" in l or "nicht transkribieren." in l and "tempel" in l]
