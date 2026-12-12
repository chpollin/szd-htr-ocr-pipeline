"""Regression checks on the frozen local evidence, without writing to it."""

from pathlib import Path
import sys
import pytest
from lxml import etree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
pytest.importorskip("saxonche")
from freeze_tei_inputs import OUT, BASE, CAT, read

pytestmark = pytest.mark.skipif(
    not (OUT / "inventory.json").exists(), reason="private SZD evidence required"
)


def test_reading_guard_and_order():
    from build_tei_review import repair_print, parse, T
    from validate_tei_review import pages

    path = BASE / "aufsatzablage/o_szd.2780.tei.xml"
    root = parse(path)
    with pytest.raises(ValueError):
        repair_print(root, path)
    row = next(
        a
        for a in read(OUT / "inventory.json")["objects"]
        if a["object_id"] == "o_szd.2780"
    )
    repair_print(root, Path(row["scans"][1]["image"]))
    assert len(list(root.iter(T + "surface"))) == 3
    parts = list(pages(root))
    assert [a["n"] for a in parts] == [1, 2]
    assert "Reich besaß" in " ".join(parts[1]["words"])


def test_real_schematron_report():
    from tei_embedded_rules import PySaxonProcessor, compile_rules, run

    with PySaxonProcessor(license=False) as proc:
        rules = compile_rules(proc)
        doc = ET.parse(CAT / "data/Biography/SZDBIO.xml").getroot()
        assert any(z.startswith("4.1 report ") for z in run(proc, rules, doc))


def test_recovery_rejects_mismatching_witness():
    from build_tei_review import recovered

    row = next(
        a
        for a in read(OUT / "inventory.json")["objects"]
        if a["object_id"] == "o_szd.2574"
    )
    evidence = read(OUT / "ingest-v1.json")["by_id"]["o_szd.2574"]
    assert set(recovered(row, evidence)) == {2}
    assert not recovered(row, evidence + evidence)
    evidence[0]["pages"].reverse()
    assert not recovered(row, evidence)


def test_review_against_prior_version():
    from validate_tei_review import pages

    folder = OUT / "candidate-v3"
    if not (folder / "manifest.json").exists():
        pytest.skip("local build required")
    rows = read(folder / "manifest.json")["objects"]
    old = read(OUT / "candidate-v2/manifest.json")["objects"]
    assert set(rows) == set(old)
    changed = {k for k, a in rows.items() if old[k]["sha256"] != a["sha256"]}
    assert changed == {k for k, a in rows.items() if a.get("rebased")} | {
        "o_szd.3528",
        "o_szd.1338",
    }
    root = ET.parse(folder / rows["o_szd.3528"]["path"]).getroot()
    assert "in the restaurants could feed" in " ".join(next(pages(root))["words"])
    assert sum(len(a.get("rebased", [])) for a in rows.values()) == 7


def test_image_recovery_preserves_readings_and_exposes_overlap():
    folder = OUT / "candidate-v4"
    if not (folder / "overlaps.json").exists():
        pytest.skip("local overlap report required")
    old = OUT / "candidate-v3"
    rows = read(folder / "manifest.json")["objects"]
    for row in rows.values():
        if not row.get("alternate_list"):
            continue

        def body(path):
            return ET.tostring(ET.parse(path / row["path"]).find(".//{*}body"))

        assert body(old) == body(folder)
    assert ["o_szd.1338", "o_szd.1475"] in read(folder / "overlaps.json")[
        "identical_sequences"
    ]
    assert read(old / "review.json")["groups"]["all"]["missing"] - read(
        folder / "review.json"
    )["groups"]["all"]["missing"] == sum(
        len(x["restored"]) for x in rows.values() if x.get("alternate_list")
    )
