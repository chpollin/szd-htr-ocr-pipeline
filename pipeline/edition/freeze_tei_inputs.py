"""Freeze local SZD evidence before producing isolated, non-authoritative TEI candidates."""

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT.parent
OUT = HOME / "szd-tei-review-20261212"
BASE = HOME / "edition-corpus-2026-12-12/szd-2"
# The catalogue as the review of 2026-12-12 read it, beside the current SZD checkout:
# git -C <SZD checkout> worktree add --detach <this path> 21da2ddb
CAT = HOME / "SZD-21da2ddb"
EDITOR = HOME / "szd-teiCrafter"
RNG = EDITOR / "docs/core/schemas/tei-p5-4.11.0/tei_all.rng"
SCANS = HOME.parent / "PROJECTS/szd-backup/data"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def write(path, obj):
    with path.open("x", encoding="utf8") as file:
        json.dump(obj, file, ensure_ascii=False, indent=2, sort_keys=True)


def freeze():
    audit = read(OUT / "inventory.json")
    prior = read(BASE / "manifest.json")["objects"]
    inputs = [OUT / "inventory.json", BASE / "manifest.json", RNG]
    for folder in (
        CAT / "data",
        HOME / "SZD/data",
        EDITOR / "docs/data",
        EDITOR / "evidence",
        EDITOR / "trial-run/return-candidate",
    ):
        inputs.extend(folder.rglob("*.xml"))
    for path in [
        EDITOR / "trial-run" / role / "docs/data" for role in ("ich", "kollegin")
    ]:
        inputs.extend(path.rglob("*.tei.xml"))
    for row in audit["objects"]:
        oid = row["object_id"]
        old = prior[oid]
        path = BASE / row["collection"] / (oid + ".tei.xml")
        if sha(path) != old["xml_sha256"]:
            raise ValueError(path)
        inputs.append(path)
    versions = {}
    for repo in [ROOT, CAT, EDITOR, HOME / "SZD"]:
        versions[repo.name] = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
        ).strip()
    reg = "data/Index/Person/SZDPER.xml"
    for rev in ("HEAD:", ":"):
        versions["SZD " + rev + reg] = hashlib.sha256(
            subprocess.check_output(["git", "-C", str(HOME / "SZD"), "show", rev + reg])
        ).hexdigest()
    files = {p.relative_to(HOME).as_posix(): sha(p) for p in inputs}
    write(OUT / "baseline-v1.json", {"version": 1, "git": versions, "files": files})
    print("baseline", len(files), sha(OUT / "baseline-v1.json"), flush=True)


if __name__ == "__main__":
    freeze()
