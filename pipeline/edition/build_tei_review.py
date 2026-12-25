"""One local candidate per SZD object. Never edit production or editorial inputs."""

import os
import re
import sys
from collections import defaultdict, Counter
from pathlib import Path
from copy import deepcopy

from lxml import etree as ET

from freeze_tei_inputs import OUT, BASE, HOME, EDITOR, CAT, SCANS, read, sha, write, RNG
from audit_tei_layers import T, ID, parse

sys.path.insert(0, str(EDITOR / "tools"))
from build_return_candidate import build_candidate

ALIASES = {
    f"o_szd.{i}": f"o_szd.{n}"
    for i, n in enumerate([3020, 3132, 3144, 3155, 3166], 99001)
}
PID = re.compile(r"o:szd\.\d+")


def catalogue():
    refs = defaultdict(list)
    no_pid = []
    for path in sorted((CAT / "data").rglob("*.xml")):
        doc = parse(path)
        for rec in doc.iter(T + "biblFull"):
            ids = {
                n.text.strip().replace(":", "_")
                for n in rec.findall('.//{*}msIdentifier//*[@type="PID"]')
                if PID.fullmatch((n.text or "").strip())
            }
            if not ids:
                no_pid.append(
                    [path.relative_to(CAT).as_posix(), rec.get(ID), rec.sourceline]
                )
            for oid in ids:
                refs[oid].append((path.relative_to(CAT).as_posix(), rec))
    return refs, no_pid


def fresh(oid, title):
    root = ET.Element(T + "TEI", nsmap={None: T[1:-1]})
    header = ET.SubElement(root, T + "teiHeader")
    file = ET.SubElement(header, T + "fileDesc")
    ET.SubElement(ET.SubElement(file, T + "titleStmt"), T + "title").text = title
    ET.SubElement(
        ET.SubElement(file, T + "publicationStmt"), T + "p"
    ).text = "Local working copy. No release."
    p = ET.SubElement(ET.SubElement(file, T + "sourceDesc"), T + "p")
    ET.SubElement(p, T + "idno", type="objectId").text = oid
    ET.SubElement(root, T + "facsimile")
    body = ET.SubElement(ET.SubElement(root, T + "text"), T + "body")
    ET.SubElement(body, T + "div", type="document", n=oid)
    return root


def agent(root):
    title = root.find(".//" + T + "titleStmt")
    stmt = ET.SubElement(title, T + "respStmt", {ID: "agent"})
    ET.SubElement(
        stmt, T + "resp"
    ).text = "Provisional reading against facsimile, pending human review"
    ET.SubElement(stmt, T + "name").text = "SZD TEI review run 1"


def graphic(root, n, path, folder):
    fac = root.find(T + "facsimile")
    surface = ET.SubElement(fac, T + "surface", {ID: f"surf_{n}"})
    if path:
        ET.SubElement(
            surface, T + "graphic", url=Path(os.path.relpath(path, folder)).as_posix()
        )
    else:
        ET.SubElement(surface, T + "desc").text = "Image unavailable locally."


def gap(parent, reason):
    ET.SubElement(ET.SubElement(parent, T + "p"), T + "gap", reason=reason)


def supply(oid, pages, folder, title):
    root = fresh(oid, title)
    div = root.find(".//" + T + "div")
    if not pages:
        root.remove(root.find(T + "facsimile"))
        gap(div, "unknownExtent")
        return root
    for i, item in enumerate(pages, 1):
        p = Path(item["file"]) if item["sha"] else None
        if p and sha(p) != item["sha"]:
            raise ValueError(p)
        graphic(root, i, p, folder)
        if oid == "o_szd.1338" and i == 3:
            list(root.iter(T + "surface"))[-1].set("corresp", "#surf_1")
            continue
        if oid == "o_szd.3528" and i == 2:
            root.find(
                ".//" + T + "surface[@xml:id='surf_2']", namespaces={"xml": ID[1:-3]}
            ).set("corresp", "#surf_1")
            continue
        ET.SubElement(div, T + "pb", n=str(i), facs=f"#surf_{i}")
        if oid == "o_szd.3528":
            if (
                item["sha"]
                != "6edaf1318893952eca8bc9344e0941f96a572bf8fbacb93e08c8a5c54604a8e4"
            ):
                raise ValueError("unverified reading")
            agent(root)
            reading = parse(OUT / "reading-3528.xml")
            text = "".join(reading.itertext())
            for word, tag in [
                ("Britain", "placeName"),
                ("Spain", "placeName"),
                ("France", "placeName"),
                ("Europe", "placeName"),
                ("Hitler", "persName"),
            ]:
                slots = [
                    (node, field)
                    for node in reading.iter()
                    for field in ("text", "tail")
                    if word in (getattr(node, field) or "")
                ]
                ((node, field),) = slots
                before, after = getattr(node, field).split(word)
                child = ET.Element(T + tag)
                child.text = word
                child.tail = after
                setattr(node, field, before)
                if field == "tail":
                    node.addnext(child)
                else:
                    node.insert(0, child)
            if "".join(reading.itertext()) != text:
                raise ValueError("markup changed transcription")
            div.append(reading)
        elif oid == "o_szd.1338":
            if i == 1:
                agent(root)
                div.append(parse(OUT / "reading-1338.xml"))
            else:
                ET.SubElement(
                    div, T + "space", unit="page", quantity="1", resp="#agent"
                )
        else:
            gap(div, "untranscribed" if p else "unavailable")
    return root


def repair_print(root, image):
    if sha(image) != "1d7604264011b69345466d2a0d26b4c86607b6498a4e733ba5a11a5e40b65b8a":
        raise ValueError(image)
    agent(root)
    nodes = [n for n in root.iter(T + "lb") if "Reich�esaß" in (n.tail or "")]
    (line,) = nodes
    before, after = line.tail.split("Reich�esaß")
    line.tail = before + "Reich"
    new = ET.Element(T + "lb", resp="#agent")
    new.tail = "besaß" + after
    line.addnext(new)
    pb = root.find('.//{*}pb[@n="3"]')
    if pb.getnext() is not None or (pb.tail or "").strip():
        raise ValueError("unexpected third page content")
    pb.getparent().remove(pb)
    list(root.iter(T + "surface"))[2].set("corresp", "#surf_2")


def recovered(row, witnesses):
    """Conservative repair only when length and all available scans agree."""
    if len(witnesses) != 1:
        return {}
    pages = witnesses[0]["pages"]
    scans = [s for s in row["scans"] if s["expected"]]
    if len(scans) != len(pages) or not any(s["image"] for s in scans):
        return {}
    pairs = list(zip(scans, pages, strict=True))
    if any(s["image"] and sha(Path(s["image"])) != p["sha"] for s, p in pairs):
        return {}
    return {s["scan"]: p for s, p in pairs if not s["image"] and p["sha"]}


def comparable(record):
    # Ignore only the record identifier, comments and formatting whitespace.
    x = deepcopy(record)
    x.attrib.pop(ID, None)
    for elem in x.iter():
        if elem.text and not elem.text.strip():
            elem.text = None
        if elem.tail and not elem.tail.strip():
            elem.tail = None
    return ET.tostring(x, method="c14n", exclusive=True, with_comments=False)


def historical(oid, source, refs, rows):
    sig = Path(source["source"]).parent.name.replace("SZ_AAP_W_", "SZ-AAP/W-")
    targets = [
        k
        for k, recs in refs.items()
        if any(
            sig == (n.text or "").strip()
            for _, rec in recs
            for n in rec.findall('.//{*}idno[@type="signature"]')
        )
    ]
    if len(targets) != 1:
        raise ValueError((oid, sig, targets))
    target = targets[0]
    scans = rows[target]["scans"]
    old = source["pages"]
    return {
        "current_signature_match": target,
        "old_count": len(old),
        "current_count": len(scans),
        "same_bytes_at_position": [
            s["scan"]
            for a, s in zip(old, scans, strict=False)
            if a["sha"] and s["image"] and a["sha"] == sha(Path(s["image"]))
        ],
    }


def make(out, alternate=None):
    frozen = read(OUT / "baseline-v1.json")
    for path, value in frozen["files"].items():
        if sha(HOME / path) != value:
            raise ValueError(path)
    rows = {r["object_id"]: r for r in read(OUT / "inventory.json")["objects"]}
    baseline = read(BASE / "manifest.json")["objects"]
    witnesses = read(OUT / "ingest-v1.json")["by_id"]
    editors = {
        p.name.split(".tei.")[0]: p for p in (EDITOR / "docs/data").rglob("*.tei.xml")
    }
    refs, no_pid = catalogue()
    schema = ET.RelaxNG(ET.parse(RNG))
    if (
        sha(OUT / "reading-3528.xml")
        != "97a237be883a567324846636130eec792f6b9589ea1fec061c962d83c3aff68b"
    ):
        raise ValueError("unverified local reading")
    if (
        sha(OUT / "reading-1338.xml")
        != "753a5e3fcc4c558b25554ef9bad0b0f9598118991f0202bda69f321f7da12fcb"
    ):
        raise ValueError("changed reading")
    out.mkdir(exist_ok=True)
    if any(p.is_file() for p in out.rglob("*")):
        raise FileExistsError(out)
    result = {}
    legacy = {}
    for alias, target in ALIASES.items():
        a, b = rows[alias], rows[target]
        if a["expected_scan_sequence"] != b["expected_scan_sequence"] or any(
            sha(Path(x["image"])) != sha(Path(y["image"]))
            for x, y in zip(a["scans"], b["scans"], strict=True)
        ):
            raise ValueError(alias)
    for oid in sorted((set(rows) | set(refs)) - set(ALIASES)):
        row = rows.get(oid, {})
        recs = refs.get(oid, [])
        storage = row.get("collection", "korrespondenzen")
        folder = out / storage
        folder.mkdir(exist_ok=True)
        has_mets = row.get("source_basis") == "mets"
        status = (
            "matched"
            if recs and has_mets
            else "catalogue_only"
            if recs
            else "mets_only"
            if has_mets
            else "legacy_ingest"
        )
        if status == "legacy_ingest":
            legacy[oid] = historical(oid, witnesses[oid][0], refs, rows)
            continue
        collection = storage
        if storage == "autographen":
            meta = read(SCANS / storage / oid / "metadata.json")
            if not meta["signature"].startswith("SZ-AAL/B"):
                raise ValueError(oid)
            collection = "altmann"
        if oid == "o_szd.3528":
            collection = "altmann"
        audit = {
            "membership": status,
            "collection": collection,
            "catalogue": [[file, r.get(ID), r.sourceline] for file, r in recs],
            "header": "provisional",
            "scan_review": "open",
            "sequence": [],
            "restored": {},
        }
        source = witnesses.get(oid, [])
        if has_mets:
            sequence = row["expected_scan_sequence"]
            audit["sequence"] = sequence
            audit["basis"] = "mets"
            root = parse(BASE / storage / (oid + ".tei.xml"))
            audit["body"] = "szd-2"
            audit["baseline"] = baseline[oid]
            if oid in editors:
                editor = parse(editors[oid])
                ep = [int(p.get("n")) for p in editor.iter(T + "pb")]
                if ep != sequence[: len(ep)]:
                    raise ValueError(oid)
                div = editor.find(".//" + T + "body/" + T + "div")
                for n in sequence[len(ep) :]:
                    ET.SubElement(div, T + "pb", n=str(n), facs=f"#surf_{n}")
                for pb in list(editor.iter(T + "pb")):
                    n = pb.get("n")
                    if n in baseline[oid]["gaps"] and (
                        pb.getnext() is None or pb.getnext().tag == T + "pb"
                    ):
                        pb.addnext(ET.Element(T + "p"))
                        ET.SubElement(
                            pb.getnext(), T + "gap", reason=baseline[oid]["gaps"][n]
                        )
                root.replace(root.find(T + "text"), deepcopy(editor.find(T + "text")))
                audit["body"] = "editor"
            for pb in root.iter(T + "pb"):
                pb.set("facs", "#surf_" + pb.get("n"))
            if alternate and oid in alternate:
                source = alternate[oid]
                ledger = source[0]
                if sha(Path(ledger["source"])) != ledger["sha"]:
                    raise ValueError(oid)
                audit["alternate_list"] = {
                    k: v for k, v in ledger.items() if k != "pages"
                }
                audit["alternate_list"]["verified_overlap"] = sum(
                    bool(s["image"]) for s in row["scans"] if s["expected"]
                )
                audit["alternate_list"]["identity"] = "unresolved, no PID substitution"
            supplied = (
                recovered(row, source)
                if any(s["image"] is None for s in row["scans"])
                else {}
            )
            for n in sequence:
                if not any(
                    el.get(ID) == f"surf_{n}" for el in root.iter(T + "surface")
                ):
                    entry = supplied.get(n)
                    img = Path(entry["file"]) if entry else None
                    if entry:
                        if sha(img) != entry["sha"]:
                            raise ValueError(img)
                        audit["restored"][n] = entry
                    graphic(root, n, img, folder)
            fac = root.find(T + "facsimile")
            if fac is not None:
                fac[:] = sorted(fac, key=lambda el: int(el.get(ID).split("_")[-1]))
            if oid == "o_szd.2780":
                repair_print(root, Path(row["scans"][1]["image"]))
                audit["scan_review"] = (
                    "2: Reich / besaß; 3: colour target of 2; partial agent review"
                )
        else:
            pages = source[0]["pages"] if len(source) == 1 else []
            if oid == "o_szd.1338":
                pages = []
                if len(source) != 2 or not any(
                    "SZ-AAP/B3.29" in "".join(r.itertext()) for _, r in recs
                ):
                    raise ValueError(oid)
                for n, digest in enumerate(
                    [
                        "ced7b02caf18b7e667e198130fed5b6c65921a478542ef801527be117b0f81ce",
                        "52bf2c7d0a90e909339364d2f7b4bc9414f21ddf74e6db531b817d91ef63dcda",
                        "d1e34c5345883082bc15ed50a613bc7bd454d7c0e2910e3cd4975e5ec3473e36",
                    ],
                    1,
                ):
                    files = [
                        Path(s["source"]).with_name(f"SZ_AAP_B3.29_{n:03}.jpg")
                        for s in source
                    ]
                    if any(sha(p) != digest for p in files):
                        raise ValueError(oid)
                    pages.append(
                        dict(
                            file=str(files[0]),
                            sha=digest,
                            kind=["note", "blank", "colour target"][n - 1],
                        )
                    )
                audit["scan_review"] = (
                    "Two readings. Both lists repeat -1. Order by filenames and content. Blank verso tentative. franz./franc., abbreviations and currency unclear. Century inferred from collection."
                )
            if oid == "o_szd.672":
                p = (
                    HOME.parent
                    / "PROJECTS/szd/Korrespondenzen/byname/unidentified/scans/SZ-SAMAK_226/SZ-SAMAK_226-scans.xml"
                )
                if "SZ-SAM/AK.226" not in p.read_text("utf8") or not any(
                    "SZ-SAM/AK.226" in "".join(r.itertext()) for _, r in recs
                ):
                    raise ValueError(oid)
                pages = [
                    {
                        "file": str(
                            p.parent / x.get("{http://www.w3.org/1999/xlink}href")
                        ),
                        "sha": None,
                        "kind": x.getparent().get("type"),
                    }
                    for x in parse(p).findall(".//{*}page")
                ]
                audit["signature_source"] = sha(p)
            if len({p["file"] for p in pages}) != len(pages):
                raise ValueError(oid)
            audit["sequence"] = list(range(1, len(pages) + 1))
            audit["ingest"] = pages
            audit["basis"] = (
                "signature"
                if oid == "o_szd.672"
                else "ingest"
                if pages
                else "unresolved"
            )
            audit["body"] = "agent" if oid in {"o_szd.3528", "o_szd.1338"} else "gap"
            if oid == "o_szd.1338":
                audit["basis"] = "provisional_visual"
            if oid == "o_szd.3528":
                audit["scan_review"] = (
                    "two agent readings; alternative scan 2; human review pending"
                )
            root = supply(oid, pages, folder, oid)
        if recs and len({comparable(rec) for _, rec in recs}) == 1:
            try:
                record = deepcopy(recs[0][1])
                if oid == "o_szd.440":
                    invalid = record.findall('.//{*}date[@when="1934-02-29"]')
                    if len(invalid) != 2:
                        raise ValueError("unexpected date variant")
                    for node in invalid:
                        del node.attrib["when"]
                    audit["omitted_invalid_when"] = "1934-02-29"
                merged = build_candidate(record, root, oid)
                if len(recs) > 1:
                    merged.attrib.pop(ID, None)
                    audit["header_equivalence"] = (
                        "same catalogue content apart from record IDs"
                    )
                if schema.validate(merged):
                    root = merged
                    audit["header"] = "catalogue"
                else:
                    audit["header_issue"] = str(schema.error_log.last_error)
            except ValueError as exc:
                audit["header_issue"] = str(exc)
        else:
            audit["header_issue"] = (
                "multiple descriptions" if recs else "no catalogue match"
            )
        # A detached candidate must never look like an approved edition.
        header = root.find(T + "teiHeader")
        encoding = header.find(T + "encodingDesc")
        if encoding is None:
            encoding = ET.Element(T + "encodingDesc")
            header.insert(1, encoding)
        project = ET.Element(T + "projectDesc")
        paragraph = ET.SubElement(project, T + "p")
        paragraph.text = f"Local review candidate. No editorial release. Body source: {audit['body']}. See manifest.json for sources, omissions and review limits."
        encoding.insert(0, project)
        if oid == "o_szd.3034":
            original = [Path(x["image"]) for x in row["scans"]]
            fragment = witnesses["o_szd.3528"][0]["pages"]
            if [sha(p) for p in original[4:6]] != [p["sha"] for p in fragment]:
                raise ValueError(oid)
            audit["scan_review"] = (
                "Overlap: 5 and 6 equal 3528/1 and 2. New list B1.110 omits both. 3 and 4 visually similar. 7 repeats 2 with target. Do not aggregate."
            )
        for el in header.iter():
            for attr in ("target", "ref"):
                value = el.get(attr) or ""
                if re.fullmatch(r"#SZD(?:MSK|LEB)\.\d+", value):
                    target = (
                        CAT
                        / "data"
                        / (
                            "Work/SZDMSK.xml"
                            if value.startswith("#SZDMSK")
                            else "PersonalDocument/SZDLEB.xml"
                        )
                    )
                    if sum(x.get(ID) == value[1:] for x in parse(target).iter()) != 1:
                        raise ValueError(value)
                    link = Path(os.path.relpath(target, folder)).as_posix() + value
                    el.set(attr, link)
                    audit.setdefault("rebased", []).append([value, link])
        dest = folder / (oid + ".tei.xml")
        if not schema.validate(root):
            raise ValueError((oid, schema.error_log.last_error))
        with dest.open("xb") as stream:
            stream.write(ET.tostring(root, encoding="utf-8", xml_declaration=True))
        result[oid] = {
            **audit,
            "path": dest.relative_to(out).as_posix(),
            "sha256": sha(dest),
        }
    write(
        out / "manifest.json",
        {
            "objects": result,
            "aliases": ALIASES,
            "legacy": legacy,
            "unassigned_descriptions": no_pid,
            "baseline": sha(OUT / "baseline-v1.json"),
            "ingest": sha(OUT / "ingest-v1.json"),
            "reading": sha(OUT / "reading-3528.xml"),
            "reading_1338": sha(OUT / "reading-1338.xml"),
            "alternate": sha(OUT / "alternate-scans.json") if alternate else None,
        },
    )
    print(len(result), Counter(r["header"] for r in result.values()))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--alternate", action="store_true")
    if parser.parse_args().alternate:
        make(OUT / "candidate-v4", read(OUT / "alternate-scans.json")["unique"])
    else:
        make(OUT / "candidate-v3")
