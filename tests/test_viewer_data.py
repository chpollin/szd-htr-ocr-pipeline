"""The viewer data say the same as the results: text, scan and status of every object.

Checked twice, for the published files in docs/ and for a fresh build, so that
neither a fault in build_viewer_data.py nor a forgotten rebuild passes. The
expected values come from the result files without the code under test.
"""

import copy
import json
import re
from itertools import zip_longest
from pathlib import Path

import pytest

import build_viewer_data
from result_files import mark_merged_correction


@pytest.fixture(scope="module")
def results(repo_root: Path) -> dict[str, dict]:
    found = {}
    for path in (repo_root / "results").glob("*/o_szd.*_gemini-3.1-flash-lite-preview.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        if path.parent.name != "groundtruth" and "collection" in data:
            found[path.stem] = data
    return found


@pytest.fixture(params=["published", "fresh build"])
def viewer_dir(request, repo_root: Path, tmp_path: Path, monkeypatch) -> Path:
    if request.param == "published":
        return repo_root / "docs"
    monkeypatch.setattr(build_viewer_data, "CATALOG_PATH", tmp_path / "catalog.json")
    monkeypatch.setattr(build_viewer_data, "DATA_DIR", tmp_path / "data")
    build_viewer_data.build()
    return tmp_path


def _expected_pages(data: dict) -> list[tuple]:
    """(position, page number, text, scan) of every page that is no colour chart."""
    provenance = data["metadata"].get("provenance") or {}
    images = data["metadata"]["images"]
    if provenance and not provenance.get("in_gams"):
        folder = f"/local-image/{data['collection']}/{data['object_id']}"
        images = [f"{folder}/IMG_{n}.jpg" for n in range(1, len(images) + 1)]
    pages = data["result"].get("pages")
    if not pages:
        return [(None, n, "", image) for n, image in enumerate(images, 1)]
    return [
        (n, page["page"], page["transcription"], images[n - 1] if n <= len(images) else None)
        for n, page in enumerate(pages, 1)
        if page.get("type") != "color_chart"
    ]


def test_every_object_shows_text_scan_and_status_of_its_result(viewer_dir, results):
    catalog = json.loads((viewer_dir / "catalog.json").read_text(encoding="utf-8"))
    entries = {o["id"]: o for o in catalog["objects"]}
    status = {
        key: (o["reviewStatus"], o.get("reviewerRecorded", True)) for key, o in entries.items()
    }
    assert status == {
        key: (review.get("status"), review.get("reviewer_recorded", True))
        for key, review in ((key, data.get("review") or {}) for key, data in results.items())
    }

    shown = {}
    for collection in catalog["collections"]:
        path = viewer_dir / "data" / f"{collection}.json"
        shown.update((o["id"], o) for o in json.loads(path.read_text(encoding="utf-8"))["objects"])
    assert shown.keys() == results.keys()

    wrong = [
        key
        for key, data in results.items()
        if shown[key]["review"] != data.get("review")
        or _expected_pages(data)
        != [
            (page.get("page_position"), page["page"], page["transcription"], image)
            for page, image in zip_longest(
                shown[key]["pages"], shown[key]["images"], fillvalue=None
            )
            if page
        ]
    ]
    assert wrong == []

    for key, data in results.items():
        title, signals = data["metadata"]["title"], data.get("quality_signals") or {}
        signature = re.search(r",\s*(SZ-[^,]+)$", title)
        assert (
            entries[key]["title"], entries[key]["signature"],
            entries[key]["needsReview"], entries[key]["needsReviewReasons"],
            shown[key]["hasTranscribedPages"],
        ) == (
            title, signature[1].strip() if signature else "",
            signals.get("needs_review", False), signals.get("needs_review_reasons", []),
            bool(data["result"].get("pages")),
        ), key
        kept = ("notes", "type", "transcription_llm", "edit_history")
        for page in shown[key]["pages"] if data["result"].get("pages") else []:
            stored = data["result"]["pages"][page["page_position"] - 1]
            assert [page.get(k) for k in kept] == [stored.get(k) for k in kept], (key, page["page"])


def test_no_check_covers_a_text_corrected_on_another_computer(results):
    """publish.py marks these after git has joined both."""
    assert [key for key, data in results.items() if mark_merged_correction(copy.deepcopy(data))] == []
    reviews = {key: data.get("review") or {} for key, data in results.items()}
    assert [k for k, r in reviews.items() if r.get("status") == "gt_verified" and "corrected_at" in r] == []


def test_layout_and_model_comparison_stand_on_their_pages(viewer_dir, results, repo_root):
    """Layout pages count the scans from 1, comparison pages from 0."""
    found = {"layout": 0, "consensus": 0}
    for collection in {data["collection"] for data in results.values()}:
        path = viewer_dir / "data" / f"{collection}.json"
        for entry in json.loads(path.read_text(encoding="utf-8"))["objects"]:
            source = repo_root / "results" / path.stem / entry["id"].split("_gemini")[0]
            layout, consensus = (Path(f"{source}_{kind}.json") for kind in found)
            if layout.exists():
                found["layout"] += 1
                regions = {
                    p["page"]: p["regions"]
                    for p in json.loads(layout.read_text(encoding="utf-8"))["pages"]
                }
                assert [p.get("layout_regions") for p in entry["pages"]] == [
                    regions.get(p["page_position"]) for p in entry["pages"]
                ], entry["id"]
            else:
                assert not any("layout_regions" in p for p in entry["pages"]), entry["id"]
            if consensus.exists():
                found["consensus"] += 1
                stored = json.loads(consensus.read_text(encoding="utf-8"))
                texts = {p["page"]: p for p in stored["judge_data"]["pages"]}
                assert [
                    (p["page"], p["cer"], p.get("transcription_a"), p.get("transcription_b"))
                    for p in entry["consensus"]["pages"]
                ] == [
                    (p["page"], p.get("cer"), *(texts.get(p["page"], {}).get(f"transcription_{m}") for m in "ab"))
                    for p in stored["consensus"]["pages"]
                ], entry["id"]
            else:
                assert entry["consensus"] is None, entry["id"]
    assert all(found.values())


def test_another_model_neither_empties_the_catalogue_nor_hides_human_work(tmp_path, monkeypatch):
    """HTR_MODEL names the model of the next run, not of the stored texts."""
    import result_files

    def write(number: int, model: str, page: dict, **more) -> None:
        data = {"result": {"pages": [{"page": 1, **page}]}, **more}
        (tmp_path / f"o_szd.{number}_{model}.json").write_text(json.dumps(data), encoding="utf-8")

    old, new = result_files.STORED_MODELS[0], "new-model"
    human = {"transcription": "b", "edit_history": [{"source": "human"}]}
    for number, page in ((1, {"transcription": "a"}), (2, {"transcription": "a"}), (3, human)):
        write(number, old, page)
    write(2, new, {"transcription": "neu"})
    write(3, new, {"transcription": "neu"})
    write(4, "comparison-model", {"transcription": "c"})
    monkeypatch.setattr(result_files, "MODEL", new)
    assert [p.name for p in result_files.list_result_files(tmp_path)] == [
        f"o_szd.1_{old}.json", f"o_szd.2_{new}.json", f"o_szd.3_{old}.json",
    ]


def test_empty_results_do_not_replace_the_catalogue(tmp_path, monkeypatch):
    monkeypatch.setattr(build_viewer_data, "RESULTS_BASE", tmp_path)
    monkeypatch.setattr(build_viewer_data, "CATALOG_PATH", tmp_path / "catalog.json")
    with pytest.raises(SystemExit):
        build_viewer_data.build()
    assert not (tmp_path / "catalog.json").exists()


def test_brackets_to_check_are_descriptions_by_the_model():
    def flagged(text):
        return build_viewer_data.bracket_pages([{"transcription": text}]) == [1]
    # Forms of the guidelines and brackets that stand on the sheet
    for text in ("[Abbildung]", "[Unterschrift]", "[Stempel: 11 SEP 1912]", "[Poststempel: WIEN]",
                 "[Marginalie: gelesen]", "[Marginalie:] gelesen", "[quer: Nachsatz]", "Klard[?] [...] [...3...]",
                 "[Nachdruck verboten.]", "[1927.]", "[Kyiv o. J.]", "[Verwirrung der Gefühle.]"):
        assert not flagged(text), text
    # From o:szd.2286 and other results
    for text in ("[Bildunterschrift: Albert Welti - Züricher Legende]", "[Abbildung: Stefan Zweig. Phot. Franz Löwy, Wien.]",
                 "[Handschriftliche Unterschrift: Stefan Zweig]", "[am linken Rand, vertikal geschrieben:]", "[eingefügt]",
                 "[Leere Seite]", "[Randnotiz links:]", "[Farbkarte und Grauskala]"):
        assert flagged(text), text


def test_show_through_needs_the_note_and_the_repeated_text():
    front = {"transcription": "Hermann Hesse", "notes": "Vorderseite."}
    back = {"transcription": "Hermann Hesse", "notes": "Rückseite, durchscheinende Schrift."}
    empty = {"transcription": "", "notes": "Rückseite, durchscheinende Schrift."}
    faint = {"transcription": "Lieber Freund", "notes": "Tinte leicht durchscheinend."}
    find = build_viewer_data.show_through_pages
    assert find([front, back]) == [2]
    assert find([front, empty]) == find([front, faint]) == find([front, front]) == []
