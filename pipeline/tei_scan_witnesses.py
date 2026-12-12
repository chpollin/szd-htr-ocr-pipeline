"""Find alternate ordered image lists by exact agreement on all available scans."""

from pathlib import Path
from collections import defaultdict
import re
from lxml import etree as ET
from freeze_tei_inputs import OUT, sha, read, write
from tei_ingest_sources import STAGING


def find():
    selected = read(OUT / "candidate-v3/review.json")["documents"]
    partial = {
        k: a["images"]
        for k, a in selected.items()
        if None in a["images"] and any(a["images"])
    }
    found = defaultdict(list)
    for xml in sorted(STAGING.rglob("*.xml")):
        try:
            root = ET.parse(
                xml, ET.XMLParser(no_network=True, resolve_entities=False)
            ).getroot()
        except ET.XMLSyntaxError:
            continue
        pages = root.findall(".//{*}page")
        for oid, known in partial.items():
            if len(pages) != len(known):
                continue
            candidates = []
            for n, (page, old) in enumerate(zip(pages, known, strict=True), 1):
                name = page.get("{http://www.w3.org/1999/xlink}href", "")
                if not name or Path(name).name != name:
                    break
                image = xml.parent / name
                if (
                    oid == "o_szd.939"
                    and not image.exists()
                    and name == f"SZ_SAM_W2_{n}.jpg"
                ):
                    image = xml.parent / f"SZ_SAM_W2-{n}.jpg"
                if (
                    oid == "o_szd.268"
                    and not image.exists()
                    and re.fullmatch(r"SZ_AAP_W2\.1_\d+\.jpg", name)
                ):
                    image = STAGING / "Werke/a/SZ_AAP_W2.1" / name
                if not image.is_file() or not image.stat().st_size:
                    break
                if old and (
                    image.stat().st_size != Path(old).stat().st_size
                    or sha(image) != sha(Path(old))
                ):
                    break
                candidates.append(dict(file=str(image), declared=name, sha=sha(image)))
            else:
                if len({c["file"] for c in candidates}) == len(known):
                    found[oid].append(
                        dict(
                            source=str(xml),
                            sha=sha(xml),
                            declared_id=root.findtext("{*}idno"),
                            pages=candidates,
                        )
                    )
    unique = {}
    for oid, lists in found.items():
        sequences = {tuple(p["sha"] for p in row["pages"]) for row in lists}
        if len(sequences) == 1:
            unique[oid] = lists[:1]
    write(OUT / "alternate-scans.json", dict(matches=found, unique=unique))
    print(
        {
            k: (len(v), partial[k].count(None), v[0]["declared_id"])
            for k, v in found.items()
        }
    )


if __name__ == "__main__":
    find()
