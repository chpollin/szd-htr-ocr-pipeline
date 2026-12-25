"""Check the frozen SIDE comparators at the same structural unit, without ranking."""

import csv
from collections import Counter, defaultdict
from lxml import etree as ET
from freeze_tei_inputs import BASE, HOME, OUT, RNG, sha, write, read


def compare():
    index = BASE.parent / "catalog.csv"
    paths = {
        "szd": RNG,
        "hersch": HOME / "DHCraft/zbz-ocr-tei/data/schema/zbz_hersch.rng",
    }
    schemas = {name: ET.RelaxNG(ET.parse(path)) for name, path in paths.items()}
    report = defaultdict(Counter)
    details = {}
    prior = {}
    with index.open(encoding="utf-8-sig", newline="") as stream:
        for record in csv.DictReader(stream):
            path = BASE.parent / record["path"]
            if sha(path) != record["sha256"] or record["path"] in details:
                raise ValueError(path)
            corpus = record["collection"]
            root = ET.parse(path, ET.XMLParser(no_network=True, resolve_entities=False))
            ids = set(root.xpath("//@xml:id"))
            body = root.find(".//{*}body")
            refs = [
                x
                for el in body.iter()
                for x in (el.get("facs") or "").split()
                if x.startswith("#")
            ]
            errors = [x for x in refs if x[1:] not in ids]
            pages = len(body.findall(".//{*}pb"))
            valid = schemas[corpus].validate(root)
            if corpus == "szd":
                if record["id"] in prior or pages != int(record["pb"]):
                    raise ValueError(record["id"])
                prior[record["id"]] = pages
            details[record["path"]] = {"rng": valid, "unresolved": errors, "pb": pages}
            report[corpus].update(
                objects=1,
                valid=int(valid),
                pb=pages,
                local=len(refs),
                missing=len(errors),
                affected=int(bool(errors)),
            )
    checkpoint = HOME / "DHCraft/zbz-ocr-tei/output/granite-v2/tei-500m-checkpoint"
    ledger = read(checkpoint / "ledger.json")
    if ledger["schema"] != sha(paths["hersch"]):
        raise ValueError("schema drift")
    files = defaultdict(list)
    status = Counter()
    for pid, row in sorted(
        ledger["pages"].items(), key=lambda x: int(x[0].rsplit("_p", 1)[1])
    ):
        files[row["xml"]].append(row["surface"])
        status[row["ocr"]] += 1
    if (
        set(files) != {p.name for p in checkpoint.glob("*_unverifiziert.xml")}
        or status != ledger["counts"]
    ):
        raise ValueError("checkpoint membership")
    for name, expected in files.items():
        doc = ET.parse(checkpoint / name)
        body = doc.find(".//{*}body")
        pages = [x.get("facs") for x in body.findall(".//{*}pb")]
        ids = [
            x.get("{http://www.w3.org/XML/1998/namespace}id")
            for x in doc.findall(".//{*}surface")
        ]
        valid = schemas["hersch"].validate(doc)
        report["hersch_checkpoint"].update(
            objects=1,
            valid=int(valid),
            pb=len(pages),
            order_mismatch=int(pages != ["#" + x for x in expected] or ids != expected),
            gaps=len(body.findall(".//{*}gap")),
        )
        details["checkpoint/" + name] = dict(
            sha=sha(checkpoint / name), rng=valid, pb=pages, expected=expected
        )
    folder = OUT / "candidate-v4"
    manifest = read(folder / "manifest.json")
    rows = manifest["objects"]
    bridge = {}
    for oid in sorted(prior.keys() | rows.keys()):
        row = rows.get(oid)
        if not row:
            if oid not in manifest["legacy"]:
                raise ValueError(oid)
            bridge[oid] = dict(side_pb=prior[oid], excluded=manifest["legacy"][oid])
            continue
        path = folder / row["path"]
        if sha(path) != row["sha256"]:
            raise ValueError(oid)
        doc = ET.parse(path)
        pb = len(doc.findall(".//{*}body//{*}pb"))
        positions = len(doc.findall(".//{*}surface"))
        if positions != len(row["sequence"]):
            raise ValueError(oid)
        report["szd_candidate_v4"].update(
            objects=1, pb=pb, positions=positions, shared=int(oid in prior)
        )
        if prior.get(oid) != pb or pb != positions:
            bridge[oid] = dict(
                side_pb=prior.get(oid),
                v4_pb=pb,
                positions=positions,
                basis=row["basis"],
                review=row["scan_review"],
            )
    print(dict(report))
    write(
        OUT / "stage-comparison-v3.json",
        dict(
            index=sha(index),
            candidate_manifest=sha(folder / "manifest.json"),
            differences=bridge,
            scopes={
                "szd": "SIDE catalog.csv szd-2, excludes auxiliary IDs",
                "hersch": "SIDE catalog.csv delivery and page_review",
                "hersch_checkpoint": "granite-v2/tei-500m-checkpoint",
                "szd_candidate_v4": "catalogue and physical METS union",
            },
            ledger=sha(checkpoint / "ledger.json"),
            states=status,
            schemas={k: sha(p) for k, p in paths.items()},
            totals=report,
            details=details,
        ),
    )


if __name__ == "__main__":
    compare()
