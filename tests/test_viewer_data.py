"""The viewer data say the same as the results: text, scan and status of every object.

Checked twice, for the published files in docs/ and for a fresh build, so that
neither a fault in build_viewer_data.py nor a forgotten rebuild passes. The
expected values come from the result files without the code under test.
"""

import json
from itertools import zip_longest
from pathlib import Path

import pytest

import build_viewer_data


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
    status = {
        o["id"]: (o["reviewStatus"], o.get("reviewerRecorded", True)) for o in catalog["objects"]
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
