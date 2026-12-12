"""Check GND forms against local, versioned SZD entries. No network or relinking."""

from collections import Counter, defaultdict
import re
from audit_tei_layers import T, ID, parse, TYPES
from freeze_tei_inputs import OUT, CAT, HOME, read, sha, write

GND = re.compile(r"https?://d-nb\.info/gnd/([0-9X-]+)")
LABEL = {
    "SZDPER": "persName",
    "SZDWRK": "title",
    "SZDORG": "orgName",
    "SZDSTA": "orgName",
}
EXPECTED = {
    "persName": "SZDPER",
    "title": "SZDWRK",
    "orgName": "SZDORG",
    "repository": "SZDSTA",
}


def check(folder):
    frozen = read(OUT / "baseline-v1.json")["files"]
    index = defaultdict(set)
    sources = {}
    repositories = defaultdict(list)
    proposals = []
    for path in (CAT / "data/Index").rglob("SZD*.xml"):
        key = path.stem
        if sha(path) != frozen[path.relative_to(HOME).as_posix()]:
            raise ValueError(path)
        root = parse(path)
        entries = [r for r in root.iter(T + TYPES[key]) if r.get(ID)]
        sources[key] = dict(sha=sha(path), entries=len(entries))
        for record in entries:
            for label in record.findall(T + LABEL[key]):
                for gnd in GND.findall(label.get("ref", "")):
                    index[gnd].add(record.get(ID))
                    if key == "SZDSTA":
                        repositories[
                            " ".join("".join(label.itertext()).split())
                        ].append([record.get(ID), label.sourceline, label.get("ref")])
    counts = defaultdict(Counter)
    docs = {}
    for oid, row in read(folder / "manifest.json")["objects"].items():
        path = folder / row["path"]
        if sha(path) != row["sha256"]:
            raise ValueError(path)
        docs[oid] = []
        for node in parse(path).iter():
            for token in (node.get("ref") or "").split():
                if "d-nb.info/gnd/" not in token:
                    continue
                tag = node.tag[len(T) :]
                wanted = EXPECTED.get(tag)
                match = GND.fullmatch(token)
                ids = sorted(index[match[1]]) if match else []
                typed = [k for k in ids if k.split(".")[0] == wanted]
                state = (
                    "unsupported_form"
                    if not match
                    else "role_open"
                    if not wanted
                    else "no_local_entry"
                    if not ids
                    else "other_register"
                    if not typed
                    else "multiple"
                    if len(typed) > 1
                    else "single"
                )
                if tag == "repository" and state == "other_register":
                    place = " ".join("".join(node.itertext()).split())
                    candidates = repositories[place]
                    if len(candidates) == 1:
                        proposals.append(
                            dict(
                                oid=oid,
                                line=node.sourceline,
                                catalogue=row["catalogue"],
                                old=token,
                                old_targets=ids,
                                exact_label=place,
                                suggested=candidates[0],
                                accepted=None,
                            )
                        )
                counts[tag][state] += 1
                docs[oid].append([node.sourceline, tag, token, state, ids])
    print(dict(counts))
    write(
        folder / "authority-check-v2.json",
        dict(
            manifest=sha(folder / "manifest.json"),
            registers=sources,
            proposals=proposals,
            counts=counts,
            documents=docs,
        ),
    )


if __name__ == "__main__":
    import sys

    check(OUT / (sys.argv[1] if len(sys.argv) > 1 else "candidate-v4"))
