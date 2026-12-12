"""Identify ordered local ingest witnesses by explicit object PID."""

from pathlib import Path
from collections import defaultdict
from lxml import etree as ET
from freeze_tei_inputs import OUT, HOME, read, sha, write

STAGING = HOME.parent / "PROJECTS/szd"


def witnesses():
    rows = read(OUT / "inventory.json")["objects"]
    wanted = {
        r["object_id"]
        for r in rows
        if r["source_basis"] == "unknown" or any(s["image"] is None for s in r["scans"])
    }
    wanted.update({"o_szd.3528", "o_szd.1338", "o_szd.672"})
    results = defaultdict(list)
    failures = []
    for path in sorted(STAGING.rglob("*.xml")):
        try:
            root = ET.parse(
                path, ET.XMLParser(no_network=True, resolve_entities=False)
            ).getroot()
        except ET.XMLSyntaxError as exc:
            failures.append([str(path), str(exc)])
            continue
        oid = (root.findtext("{*}idno") or "").strip().replace(":", "_")
        if oid not in wanted:
            continue
        pages = []
        for page in root.findall(".//{*}page"):
            ref = page.get("{http://www.w3.org/1999/xlink}href", "")
            if not ref or Path(ref).name != ref:
                raise ValueError(path)
            file = path.parent / ref
            pages.append(
                {
                    "file": str(file),
                    "kind": page.getparent().get("type"),
                    "sha": sha(file)
                    if file.is_file() and file.stat().st_size
                    else None,
                }
            )
        results[oid].append({"source": str(path), "sha": sha(path), "pages": pages})
    return {"by_id": results, "invalid_xml": failures}


if __name__ == "__main__":
    write(OUT / "ingest-v1.json", witnesses())
