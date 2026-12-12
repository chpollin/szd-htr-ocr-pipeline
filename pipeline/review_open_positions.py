"""Join the v4 OCR screening and scan checks with per-object review tasks."""

import sys
from collections import Counter, defaultdict
from pathlib import Path
from check_review_images import inspect
from freeze_tei_inputs import OUT, sha, read, write


def main():
    folder = OUT / (sys.argv[1] if len(sys.argv) > 1 else "candidate-v6")
    prev = OUT / "candidate-v4"
    raw = OUT / "ocr-leads-v1"
    input_data = read(raw / "inputs.json")
    if input_data["manifest"] != sha(prev / "manifest.json"):
        raise ValueError("unexpected screening cohort")
    errors = read(prev / "decode.json")
    if errors["manifest"] != input_data["manifest"]:
        raise ValueError("wrong image version")
    screen = defaultdict(dict)
    counts = Counter()
    for k, i, file in input_data["jobs"]:
        if file:
            item = read(raw / f"{k}-{i}.json")
            if item["oid"] != k or item["n"] != i or item["sha"] != sha(Path(file)):
                raise ValueError((k, i))
            state = (
                "failed"
                if item["code"]
                else "output"
                if item["text"].strip()
                else "empty"
            )
        else:
            state = "no_file"
        counts[state] += 1
        screen[k][i] = state
    rows = read(folder / "manifest.json")["objects"]
    checks = read(folder / "validation-v2.json")
    images = read(folder / "review.json")["documents"]
    proposals = read(folder / "authority-check-v2.json")["proposals"]
    donors = read(folder / "reading-leads.json")
    tasks = {}
    for k, row in rows.items():
        check = checks[k]
        if (
            check["issues"]
            or not check["rng"]
            or check["schematron"]
            or sha(folder / row["path"]) != row["sha256"]
        ):
            raise ValueError(k)
        for file in images[k]["images"]:
            if not file:
                continue
            result = errors["images"].get(file)
            if result is None:
                result = inspect(file)
            if "error" in result:
                raise ValueError(file)
        tasks[k] = dict(
            collection=row["collection"],
            catalogue=row.get("header_issue"),
            text_pages=check["text_pages"],
            gaps=[p["n"] for p in check["pages"] if p["gaps"]],
            no_text_no_gap=check["empty_unclassified"],
            unavailable=sorted(
                set(check["missing"]) - set(map(int, row.get("unreadable", {})))
            ),
            damaged=list(map(int, row.get("unreadable", {}))),
            comparison_only=row.get("comparison_only", []),
            scan_review=row["scan_review"],
            ocr_v4=screen[k],
            donor_positions=sorted(
                {a["position"] for a in donors.get(k, []) if not a["placeholder"]}
            ),
            repository_proposals=[a["suggested"] for a in proposals if a["oid"] == k],
            human_acceptance=None,
        )
    write(
        folder / "open-positions.json",
        dict(manifest=sha(folder / "manifest.json"), ocr_v4=counts, objects=tasks),
    )
    print(len(tasks), counts)


if __name__ == "__main__":
    main()
