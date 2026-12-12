"""Derive review tasks and local scan paths without modifying any TEI."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote
from lxml import etree as ET
from freeze_tei_inputs import CAT, HOME, sha, read, write

T = "{http://www.tei-c.org/ns/1.0}"
ID = "{http://www.w3.org/XML/1998/namespace}id"


def report(folder):
    manifest = read(folder / "manifest.json")
    rows = manifest["objects"]
    checks = read(folder / "validation-v2.json")
    if set(rows) != set(checks):
        raise ValueError("validation set")
    fragments = {
        r[2][1:] for obj in checks.values() for r in obj["unresolved_fragments"]
    }
    lookup = defaultdict(list)
    for path in (CAT / "data").rglob("*.xml"):
        for el in ET.parse(
            path, ET.XMLParser(no_network=True, resolve_entities=False)
        ).iter():
            if el.get(ID) in fragments:
                lookup[el.get(ID)].append(
                    [path.relative_to(CAT).as_posix(), el.sourceline]
                )
    groups = defaultdict(Counter)
    docs = {}
    tags = defaultdict(Counter)
    for oid, row in rows.items():
        path = folder / row["path"]
        if sha(path) != row["sha256"]:
            raise ValueError(path)
        root = ET.parse(path)
        a = checks[oid]
        collection = row["collection"]
        kind = root.findtext(".//{*}publicationStmt/{*}ab") or "undetermined"
        kind = " ".join(kind.split())
        images = []
        for surface in root.iter(T + "surface"):
            g = surface.find(T + "graphic")
            if g is None:
                images.append(None)
                continue
            image = (path.parent / unquote(g.get("url"))).resolve(strict=True)
            if not image.is_relative_to(
                HOME.parent / "PROJECTS"
            ) or image.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                raise ValueError(image)
            images.append(str(image))
        if images.count(None) != len(a["missing"]):
            raise ValueError(oid)
        for key in ["all", collection, collection + "/" + kind]:
            counts = groups[key]
            counts.update(
                objects=1,
                positions=len(images),
                missing=len(a["missing"]),
                pages=len(a["pages"]),
                with_text=int(bool(a["text_pages"])),
                text_pages=a["text_pages"],
                empty=len(a["empty_unclassified"]),
                provisional=int(row["header"] != "catalogue"),
                names=len(a["lexical_candidates"]),
                matches=sum(x[4] == "label-match" for x in a["register_refs"]),
                fragments=len(a["unresolved_fragments"]),
                with_gaps=int("gap" in a["body_tags"]),
                technical_failure=int(
                    bool(a["issues"] or a["schematron"] or not a["rng"])
                ),
            )
            counts.update(x[3].split(".")[0] for x in a["register_refs"])
            tags[key].update({"body/" + k: n for k, n in a["body_tags"].items()})
            tags[key].update(
                "header/" + ET.QName(x).localname
                for x in root.find(T + "teiHeader").iter()
                if isinstance(x.tag, str)
            )
        docs[oid] = dict(
            images=images,
            kind=kind,
            scan_review=row["scan_review"],
            human_acceptance=None,
            fragment_targets=[[x, lookup[x[2][1:]]] for x in a["unresolved_fragments"]],
        )
    output = {
        "manifest": sha(folder / "manifest.json"),
        "validation": sha(folder / "validation-v2.json"),
        "groups": groups,
        "tags": tags,
        "documents": docs,
    }
    write(folder / "review.json", output)
    print(groups["all"], len(groups))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    report(p.parse_args().folder.resolve())
