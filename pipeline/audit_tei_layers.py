"""Validate independent local SZD source layers. Never rewrite a source."""

from collections import Counter
import re
from lxml import etree as ET
from freeze_tei_inputs import OUT, CAT, HOME, ROOT, RNG, read, sha, write
from tei_embedded_rules import PySaxonProcessor, compile_rules, run

T = "{http://www.tei-c.org/ns/1.0}"
ID = "{http://www.w3.org/XML/1998/namespace}id"
TYPES = {"SZDPER": "person", "SZDORG": "org", "SZDSTA": "org", "SZDWRK": "bibl"}
REF = re.compile(r"(SZDPER|SZDORG|SZDSTA|SZDWRK)\.[\w.-]+")


def parse(path):
    doc = ET.parse(path, ET.XMLParser(no_network=True, resolve_entities=False))
    if doc.docinfo.doctype:
        raise ValueError(f"Unexpected DTD {path}")
    return doc.getroot()


def registers():
    names = {}
    ids = {}
    for path in (CAT / "data/Index").rglob("SZD*.xml"):
        key = path.stem
        for item in parse(path).iter(T + TYPES[key]):
            ident = item.get(ID)
            if not ident:
                continue
            if ident in ids:
                raise ValueError(ident)
            ids[ident] = key
            names[ident] = set(
                " ".join("".join(el.itertext()).split()).casefold()
                for el in item
                if el.tag in (T + "persName", T + "orgName", T + "title")
            )
    return ids, names


def audit(root, resources):
    proc, compiled, schema, ids, names = resources
    info = {"root": ET.QName(root).localname}
    if root.tag != T + "TEI":
        return info
    info["rng"] = schema.validate(root)
    if not info["rng"]:
        info["rng_messages"] = [str(z) for z in schema.error_log][:8]
    info["schematron"] = run(proc, compiled, root)
    body = root.find(T + "text/" + T + "body")
    info["body_text"] = body is not None and bool("".join(body.itertext()).strip())
    info["body_tags"] = (
        Counter(ET.QName(x).localname for x in body.iter() if isinstance(x.tag, str))
        if body is not None
        else {}
    )
    local = {n.get(ID) for n in root.iter() if n.get(ID)}
    refs = []
    other = []
    for node in root.iter():
        if not isinstance(node.tag, str):
            continue
        tag = ET.QName(node).localname
        for name, value in node.attrib.items():
            if name == ID:
                continue
            for key in REF.finditer(value):
                target = key[0]
                wanted = {
                    "persName": {"SZDPER"},
                    "orgName": {"SZDORG", "SZDSTA"},
                    "repository": {"SZDSTA"},
                    "title": {"SZDWRK"},
                }.get(tag)
                status = (
                    "missing"
                    if target not in ids
                    else "type-conflict"
                    if wanted and ids[target] not in wanted
                    else "unassessed"
                )
                if status == "unassessed" and " ".join(
                    "".join(node.itertext()).split()
                ).casefold() in names[target] - {""}:
                    status = "label-match"
                refs.append([node.sourceline, tag, name, target, status])
            if name in {
                "resp",
                "facs",
                "corresp",
                "target",
                "ref",
                "who",
                "change",
                "source",
                "sameAs",
                "ana",
                "anaRef",
                "next",
                "prev",
                "copyOf",
            }:
                for token in value.split():
                    if (
                        token.startswith("#")
                        and token[1:] not in local
                        and not REF.fullmatch(token[1:])
                    ):
                        other.append([node.sourceline, name, token])
    info["register_refs"] = refs
    info["unresolved_fragments"] = other
    return info


def resources(proc):
    return proc, compile_rules(proc), ET.RelaxNG(ET.parse(RNG)), *registers()


def main():
    frozen = read(OUT / "baseline-v1.json")
    paths = [HOME / name for name in frozen["files"] if name.endswith(".xml")]
    paths.extend(ROOT.glob("results/*/*.tei.xml"))
    with PySaxonProcessor(license=False) as proc:
        ctx = resources(proc)
        report = {}
        for path in paths:
            digest = sha(path)
            name = path.relative_to(HOME).as_posix()
            if name in frozen["files"] and frozen["files"][name] != digest:
                raise ValueError(f"Changed input {path}")
            try:
                entry = audit(parse(path), ctx)
            except (ET.XMLSyntaxError, ValueError) as err:
                entry = {"error": str(err)}
            report[name] = {"sha256": digest, **entry}
        write(OUT / "layers-v1.json", report)
        print(
            len(report),
            Counter(
                (v.get("root"), v.get("rng"), bool(v.get("schematron")))
                for v in report.values()
            ),
        )


if __name__ == "__main__":
    main()
