"""Local OCR leads for textless v4 objects. Never populate a TEI automatically."""

import io
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
from freeze_tei_inputs import OUT, read, sha, write

ENGINE = Path("C:/Program Files/Tesseract-OCR/tesseract.exe")
V4 = OUT / "candidate-v4"
DEST = OUT / "ocr-leads-v1"


def inspect(item):
    try:
        process(item)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        oid, n, path = item
        target = DEST / f"{oid}-{n}.json"
        if target.exists():
            raise
        write(
            target,
            dict(oid=oid, n=n, sha=sha(Path(path)), code=-1, text="", log=str(exc)),
        )


def process(item):
    oid, n, path = item
    target = DEST / f"{oid}-{n}.json"
    if not path:
        return
    image = Path(path)
    digest = sha(image)
    if target.exists():
        if read(target)["sha"] != digest:
            raise ValueError(path)
        return
    with Image.open(image) as pic:
        pic.draft("L", (800, 800))
        pic.thumbnail((1350, 1350))
        buffer = io.BytesIO()
        pic.convert("L").save(buffer, format="PNG")
    run = subprocess.run(
        [str(ENGINE), "stdin", "stdout", "-l", "eng", "--psm", "3"],
        input=buffer.getvalue(),
        capture_output=True,
        timeout=90,
        env={**os.environ, "OMP_THREAD_LIMIT": "1"},
    )
    write(
        target,
        dict(
            oid=oid,
            n=n,
            sha=digest,
            code=run.returncode,
            text=run.stdout.decode("utf8"),
            log=run.stderr.decode("utf8", "replace"),
        ),
    )


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True)
    stats = read(V4 / "validation-v2.json")
    docs = read(V4 / "review.json")["documents"]
    jobs = sorted(
        [
            (k, n, p)
            for k, d in docs.items()
            if not stats[k]["text_pages"]
            for n, p in enumerate(d["images"], 1)
        ],
        key=lambda x: x[1],
    )
    if not (DEST / "inputs.json").exists():
        write(
            DEST / "inputs.json",
            dict(
                version=sha(ENGINE),
                language=sha(ENGINE.parent / "tessdata/eng.traineddata"),
                manifest=sha(V4 / "manifest.json"),
                jobs=jobs,
            ),
        )
    if read(DEST / "inputs.json")["jobs"] != list(map(list, jobs)):
        raise ValueError("input drift")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(inspect, jobs))
    print(len(jobs), len(list(DEST.glob("o_szd.*.json"))))
