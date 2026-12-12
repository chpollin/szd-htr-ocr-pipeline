"""Distinguish a path that exists from an image that decodes locally."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
from freeze_tei_inputs import OUT, read, sha, write


def inspect(path):
    try:
        with Image.open(path) as image:
            original = image.size
            image.draft("L", (128, 128))
            image.load()
            return dict(size=original, format=image.format)
    except (OSError, ValueError, Image.DecompressionBombError) as err:
        return dict(error=str(err), sha=sha(Path(path)))


if __name__ == "__main__":
    folder = OUT / "candidate-v4"
    report = read(folder / "review.json")
    files = sorted(
        {p for row in report["documents"].values() for p in row["images"] if p}
    )
    with ThreadPoolExecutor(max_workers=4) as pool:
        result = dict(zip(files, pool.map(inspect, files), strict=True))
    write(folder / "decode.json", dict(manifest=report["manifest"], images=result))
    print(len(result), sum("error" in x for x in result.values()))
