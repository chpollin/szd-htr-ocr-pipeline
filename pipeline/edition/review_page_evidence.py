"""Separate observed scan content, declared roles and transcription states."""

import hashlib
import sys
from collections import Counter, defaultdict
from pathlib import Path
from PIL import Image
from freeze_tei_inputs import read, write, sha, SCANS
from audit_tei_layers import parse
from continue_tei_review import BASE, NEXT, TEXT, DIGESTS


def roles(path):
    root = parse(path)
    mapping = {x.get("ID"): x.get("TYPE") for x in root.iterfind(".//{*}div")}
    physical = {
        x.get("ID"): [a.get("FILEID") for a in x.findall("{*}fptr")]
        for x in root.iterfind(".//{*}div")
    }
    result = defaultdict(set)
    ns = "{http://www.w3.org/1999/xlink}"
    for x in root.iterfind(".//{*}smLink"):
        for key in physical.get(x.get(ns + "to"), []):
            if (
                key
                and key.startswith("IMG.")
                and (role := mapping.get(x.get(ns + "from")))
            ):
                result[int(key.split(".")[1])].add(role)
    return result


def observed(k, n):
    if k in TEXT:
        if n == 3:
            return "colour_view_of_1" if k == 1568 else "colour_view_of_2"
        if k == 1568 and n == 2:
            return "offset_without_message"
        return "text"
    if k == 231 and 162 <= n <= 176:
        return "blank" if n < 176 else "text"
    if k in (179, 196, 197, 198):
        return "text"
    return "not_inspected_here"


def raster(path):
    with Image.open(path) as a:
        return [
            a.mode,
            a.size,
            a.getexif().get(274),
            hashlib.sha256(a.tobytes()).hexdigest(),
        ]


def pairs(images):
    records = []
    for a, i, b, j in [
        (2291, 67, 2291, 68),
        (2559, 1, 2559, 2),
        (351, 140, 351, 141),
        *((2550, n, 2553, n) for n in (2, 4, 5)),
        *((3264, n, 3265, n) for n in (5, 7)),
    ]:
        paths = [
            Path(images[f"o_szd.{k}"]["images"][n - 1]) for k, n in [(a, i), (b, j)]
        ]
        hashes = list(map(sha, paths))
        left, right = map(raster, paths)
        if hashes[0] == hashes[1] or left != right:
            raise ValueError(paths)
        records.append(dict(positions=[[a, i], [b, j]], hashes=hashes, raster=left))
    return records


def main(folder=NEXT):
    old = read(BASE / "open-positions.json")["objects"]
    manifest = read(folder / "manifest.json")
    docs = read(folder / "review.json")["documents"]
    checks = read(folder / "validation-v2.json")
    mets = {p.parent.name: p for p in SCANS.glob("*/o_szd.*/mets.xml")}
    groups = defaultdict(Counter)
    details = {}
    for oid, row in manifest["objects"].items():
        k = int(oid.split(".")[1])
        cohort = (
            "no_text"
            if not old[oid]["text_pages"]
            else "gaps_or_empty"
            if old[oid]["gaps"] or old[oid]["no_text_no_gap"]
            else "other"
        )
        counts = groups[cohort]
        counts["objects"] += 1
        doc = docs[oid]
        by_n = {x["n"]: x for x in checks[oid]["pages"]}
        labels = roles(mets[oid]) if oid in mets else {}
        positions = {}
        for n, file in zip(row["sequence"], doc["images"], strict=True):
            p = by_n.get(n)
            status = (
                "no_pb"
                if not p
                else ("partial" if p["gaps"] else "text_present")
                if p["chars"]
                else "gap"
                if p["gaps"]
                else "empty"
            )
            seen = (
                observed(k, n)
                if file
                else "damaged"
                if str(n) in row.get("unreadable", {})
                else "missing"
            )
            evidence = row.get("reading_batch", {}).get(str(n))
            if evidence:
                if not file or sha(Path(file)) != evidence["sha"]:
                    raise ValueError((oid, n))
                seen = evidence["scan"]
            positions[n] = dict(tei=status, scan=seen, mets=sorted(labels.get(n, [])))
            counts["positions"] += 1
            counts["scan_" + seen] += 1
            counts["tei_" + status] += 1
        details[oid] = dict(
            v6_group=cohort,
            positions=positions,
            mets_sha=sha(mets[oid]) if oid in mets else None,
            review_digest=DIGESTS.get(k),
            human_acceptance=None,
        )
    write(
        folder / "page-evidence.json",
        dict(
            manifest=sha(folder / "manifest.json"),
            groups=groups,
            objects=details,
            raster_pairs=pairs(docs),
        ),
    )
    print(dict(groups))


if __name__ == "__main__":
    main(NEXT.parent / sys.argv[1] if len(sys.argv) > 1 else NEXT)
