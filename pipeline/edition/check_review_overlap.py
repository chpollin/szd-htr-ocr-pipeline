"""Inventory byte-identical images and sequences. Do not equate catalogue objects."""

from collections import defaultdict
from pathlib import Path
from freeze_tei_inputs import OUT, read, sha, write


def overlaps(folder):
    report = read(folder / "review.json")
    if report["manifest"] != sha(folder / "manifest.json"):
        raise ValueError("manifest changed")
    by_size = defaultdict(list)
    objects = report["documents"]
    for oid, row in objects.items():
        for n, image in enumerate(row["images"], 1):
            if image:
                by_size[Path(image).stat().st_size].append((oid, n, image))
    hashes = defaultdict(list)
    reverse = {}
    for bucket in by_size.values():
        if len(bucket) < 2:
            continue
        for oid, n, image in bucket:
            digest = sha(Path(image))
            hashes[digest].append((oid, n))
            reverse[oid, n] = digest
    repeats = {k: v for k, v in hashes.items() if len(v) > 1}
    sequences = defaultdict(list)
    for oid, row in objects.items():
        seq = tuple(reverse.get((oid, n)) for n in range(1, len(row["images"]) + 1))
        if seq and all(seq):
            sequences[seq].append(oid)
    groups = [v for v in sequences.values() if len(v) > 1]
    write(
        folder / "overlaps.json",
        dict(manifest=report["manifest"], images=repeats, identical_sequences=groups),
    )
    print(len(repeats), groups)


if __name__ == "__main__":
    import sys

    overlaps(OUT / (sys.argv[1] if len(sys.argv) > 1 else "candidate-v4"))
