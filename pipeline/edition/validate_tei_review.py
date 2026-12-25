"""Cross-check local TEI candidates against frozen page lists and register evidence."""

import argparse
import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote
from lxml import etree as ET
from audit_tei_layers import ID, T, parse, audit, resources, PySaxonProcessor
from freeze_tei_inputs import CAT, sha, read, write


def name_index():
    index = defaultdict(set)
    for path in (CAT / "data/Index").rglob("SZD*.xml"):
        for record in parse(path).iter():
            ident = record.get(ID)
            if not ident:
                continue
            for el in record:
                if el.tag not in (T + "persName", T + "orgName", T + "title"):
                    continue
                words = " ".join(" ".join(el.itertext()).split())
                if el.tag == T + "persName":
                    words = " ".join(
                        (el.findtext(T + n) or "").strip()
                        for n in ["forename", "surname"]
                    ).strip()
                if len(words) >= 8 and " " in words and len(words) <= 85:
                    index[words.casefold()].add(ident)
    return index


def pages(root):
    page = None
    body = root.find(T + "text/" + T + "body")
    for event, node in ET.iterwalk(body, events=("start", "end", "comment", "pi")):
        if event == "start" and node.tag == T + "pb":
            if page:
                yield page
            page = {
                "n": int(node.get("n")),
                "target": node.get("facs"),
                "words": [],
                "gaps": [],
            }
        if not page:
            continue
        if event == "start" and node.tag == T + "gap":
            page["gaps"].append(node.get("reason"))
        value = node.text if event == "start" else node.tail
        if value and value.strip():
            page["words"].append(value.strip())
    if page:
        yield page


def test_object(path, oid, row, ctx, terms, pattern):
    if sha(path) != row["sha256"]:
        raise ValueError(path)
    root = parse(path)
    obj = audit(root, ctx)
    issues = []
    if [x.get("n") for x in root.findall(".//{*}body/{*}div[@type='document']")] != [
        oid
    ]:
        issues.append("body_object_id")
    if [n.text for n in root.findall(".//{*}idno[@type='objectId']")] != [oid]:
        issues.append("objectId")
    if row["header"] == "catalogue" and oid.replace("_", ":") not in [
        n.text for n in root.findall(".//{*}idno[@type='PID']")
    ]:
        issues.append("catalogue_pid")
    surfaces = {s.get(ID): s for s in root.iter(T + "surface")}
    if list(surfaces) != [f"surf_{n}" for n in row["sequence"]]:
        issues.append("surface_order")
    missing = []
    for n in row["sequence"]:
        s = surfaces.get(f"surf_{n}")
        g = s.find(T + "graphic") if s is not None else None
        if g is None:
            missing.append(n)
            continue
        image = (path.parent / unquote(g.get("url"))).resolve()
        restored = row["restored"].get(str(n))
        if restored and (
            image != Path(restored["file"])
            or not image.is_file()
            or sha(image) != restored["sha"]
        ):
            issues.append(f"alternate_scan:{n}")
        if not image.is_file() or image.stat().st_size == 0:
            issues.append(f"missing_graphic:{n}")
        if (
            row["basis"] == "mets"
            and n not in map(int, row["restored"])
            and (
                image.parent.parent.name != oid
                or image.name.lower() not in {f"img_{n}.jpg", f"img.{n}.jpg"}
            )
        ):
            issues.append(f"binding:{n}")
    for old, link in row.get("rebased", []):
        file, ident = link.split("#")
        target = (path.parent / file).resolve()
        if (
            not target.is_relative_to(CAT)
            or not any(link in x.attrib.values() for x in root.iter())
            or sum(x.get(ID) == ident for x in parse(target).iter()) != 1
        ):
            issues.append("catalogue_link:" + old)
    parts = list(pages(root))
    seq = row["sequence"]
    if row.get("alternate_view"):
        if (
            row["alternate_view"] != seq[-1]
            or surfaces.get(f"surf_{seq[-1]}", {}).get("corresp") != "#surf_1"
        ):
            issues.append("alternate_view")
        seq = seq[:-1]
    elif oid in {"o_szd.2780", "o_szd.3528", "o_szd.1338"}:
        seq = seq[:-1]
    if [p["n"] for p in parts] != seq:
        issues.append("page_order")
    candidates = []
    for p in parts:
        if p["target"] != f"#surf_{p['n']}":
            issues.append("anchor")
        text = " ".join(p.pop("words"))
        p["chars"] = len(text)
        for hit in pattern.finditer(text.casefold()):
            candidates.append(
                [p["n"], hit.start(), hit.group(), sorted(terms[hit.group()])]
            )
    obj.update(
        issues=issues,
        missing=missing,
        pages=parts,
        lexical_candidates=candidates,
        text_pages=sum(p["chars"] > 0 for p in parts),
        empty_unclassified=[p["n"] for p in parts if not p["chars"] and not p["gaps"]],
    )
    return obj


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder.resolve()
    rows = read(folder / "manifest.json")["objects"]
    if set(folder.rglob("*.tei.xml")) != {folder / r["path"] for r in rows.values()}:
        raise ValueError("unaccounted file")
    index = name_index()
    # Restrict first-pass search to exact multiword names. Review candidates only.
    pattern = re.compile(
        r"(?<!\w)(?:"
        + "|".join(re.escape(n) for n in sorted(index, key=lambda x: (-len(x), x)))
        + r")(?!\w)"
    )
    results = {}
    with PySaxonProcessor(license=False) as proc:
        ctx = resources(proc)
        for oid, row in rows.items():
            results[oid] = test_object(
                folder / row["path"], oid, row, ctx, index, pattern
            )
    write(folder / "validation-v2.json", results)
    print(
        Counter(
            (r["rng"], bool(r["schematron"]), bool(r["issues"]))
            for r in results.values()
        )
    )


if __name__ == "__main__":
    main()
