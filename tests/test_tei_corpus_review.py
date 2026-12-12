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


def test_refined_corpus_preserves_object_identity():
    current = OUT / "candidate-v6"
    if not (current / "manifest.json").exists():
        pytest.skip("local successor required")
    from freeze_tei_inputs import sha
    from validate_tei_review import pages

    prior = read(OUT / "candidate-v4/manifest.json")["objects"]
    manifest = read(current / "manifest.json")
    rows = manifest["objects"]
    assert set(prior) == set(rows)
    changed = {k for k, r in rows.items() if prior[k]["sha256"] != r["sha256"]}
    assert changed == set(manifest["changed"])
    for k in changed:
        row = rows[k]
        path = current / row["path"]
        assert sha(path) == row["sha256"]
        doc = ET.parse(path)
        assert doc.find(".//{*}body/{*}div").get("n") == k
        assert prior[k]["body"] != "editor"
    note = ET.parse(current / rows["o_szd.1475"]["path"])
    assert [p["n"] for p in pages(note)] == [1, 2]
    first = " ".join(next(pages(note))["words"])
    assert first.index("Okt 37") < first.index("10340") < first.index("Aug 39")
    card = ET.parse(current / rows["o_szd.672"]["path"])
    assert not card.findall(".//{*}graphic")
    assert len(rows["o_szd.672"]["comparison_only"]) == 3
    for oid in ("o_szd.2233", "o_szd.2291"):
        assert rows[oid]["unreadable"]
    assert rows["o_szd.231"]["restored"]["96"]["sha"].startswith("ae1c1cb1")
    assert sum(a["body"] == "partial_agent" for a in rows.values()) == 4


def test_reading_evidence():
    from freeze_tei_inputs import sha

    folder = OUT / "candidate-v7"
    e = read(folder / "page-evidence.json")
    assert e["manifest"] == sha(folder / "manifest.json")
    assert sum(x["positions"] for x in e["groups"].values()) == 21596
    assert e["groups"]["gaps_or_empty"]["objects"] == 1809
    assert e["objects"]["o_szd.1568"]["positions"]["3"]["scan"] == "colour_view_of_1"
    assert e["objects"]["o_szd.2664"]["positions"]["2"]["tei"] == "partial"
    assert len(e["raster_pairs"]) == 8
    for x in read(folder / "open-positions.json")["objects"].values():
        assert not set(x["damaged"]) & set(x["unavailable"])


def test_second_scan_review():
    from freeze_tei_inputs import sha
    from apply_scan_readings import section

    folder = OUT / "candidate-v9"
    manifest = read(folder / "manifest.json")
    assert manifest["previous"] == sha(OUT / "candidate-v7/manifest.json")
    assert manifest["reading_input"] == sha(OUT / "readings-v8.json")
    rows = manifest["objects"]
    for number in [179, 196, 197, 198]:
        row = rows[f"o_szd.{number}"]
        div = ET.parse(folder / row["path"]).find(".//{*}body/{*}div")
        assert div.get("n") == f"o_szd.{number}"

        def text(n):
            return " ".join("".join(p.itertext()) for p in section(div, n)[1])

        assert "pick-pochet" not in text(6)
        assert "vierges de l'esprit" in text(13)
        assert "on touve" in text(15)
        assert (row["reading_batch"]["11"]["source"] == "own") == (number in [197, 198])
    assert "konrtollieren" in (folder / rows["o_szd.939"]["path"]).read_text("utf8")
    controls = read(folder / "sent-controls.json")
    cases = [x for x in controls["records"] if "date_precision" in x["flags"]]
    assert {x["oid"] for x in cases} == {
        f"o_szd.{n}" for n in [388, 482, 617, 652, 937]
    }
    assert all(len(x["date_source_matches"]) == 1 for x in cases)
    assert controls["manifest"] == sha(folder / "manifest.json")
