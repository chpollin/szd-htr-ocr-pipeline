"""Apply a bounded visual review to v12. Keep evidence of failed parsing independent of scan content."""

import gzip
import json
from copy import deepcopy
from pathlib import Path
from lxml import etree as ET
from apply_scan_readings import section
from audit_tei_layers import T, parse
from build_tei_review import agent
from freeze_tei_inputs import OUT, read, sha, write, RNG
from rebind_witnesses import LEDGER, paragraph, DEST as BASE

DEST = OUT / "candidate-v13"

# Explicitly inspected pairs, not a rule extrapolated to other notebooks or chapters.
BACKS = {
    1,
    5,
    9,
    13,
    17,
    23,
    27,
    31,
    35,
    *range(41, 126, 4),
    135,
    141,
    161,
    165,
    169,
    177,
    181,
    185,
    193,
    197,
    201,
    207,
    213,
    219,
    223,
    229,
    233,
    237,
    241,
    245,
    251,
    255,
    265,
    281,
    285,
    291,
    295,
    301,
    307,
    311,
    315,
    319,
    323,
    327,
    331,
    335,
    339,
    347,
    353,
    357,
    361,
    369,
    373,
    385,
    397,
    405,
    409,
    413,
    417,
    421,
}
HAND = {n + 1 for n in BACKS} | {37, 38, 344}
VIEWS = {939: {427: 425}, 76: {57: 56, 60: 59}, 71: {52: 48, 53: 49, 54: 50}}
ANCHORS = {
    42: "Flugzeug besorgen",
    45: "Se vivo, cresco",
    48: "Jollos. 28256",
    50: "Mario Puccini",
    52: "A Short Introduction to the\nHistory of Human Stupidity\nWalter B. Pitkin",
    53: "Signora {Nagliati}",
    54: "Grand Hotel",
}


def role(i, n):
    if n in VIEWS[i]:
        return "colour_view_of_" + str(VIEWS[i][n])
    if i == 939:
        if n in BACKS:
            return "no_own_writing"
        if n in HAND:
            return "handwriting"
        return "typescript" if n % 2 else "show_through"
    if i == 76:
        if 35 <= n <= 39 or n == 55:
            return "no_own_writing"
        if n == 56:
            return "cover"
        if n == 59:
            return "show_through"
        if n <= 3:
            return "print"
        if n == 58:
            return "typescript"
        return "heading" if 27 <= n <= 34 else "handwriting"
    if n in (1, 50):
        return "cover"
    if n == 51:
        return "background"
    if n == 34:
        return "show_through"
    if n in (35, 36, 49):
        return "no_own_writing"
    if n == 47:
        return "print"
    return "handwriting"


def intervention(i, n, old):
    if i == 71 and 37 <= n <= 47:
        paragraphs = section(old, n - 1)[1]
        if not paragraphs or any(y.tag != T + "lb" for p in paragraphs for y in p):
            raise ValueError(n)
        return [
            paragraph("\n".join(s.strip() for s in p.itertext() if s.strip()))
            for p in paragraphs
        ], f"v12 pb {n - 1}, displaced sequence"
    if i == 71 and n == 48:
        p = paragraph(
            "F. G. Brieger\nEscola {Agricola}\nSuperior da\nUniversidade de São\nPaulo. Piracicaba\n(São Paulo, Brasil)"
        )
        return [p], "slip rotated 180 degrees, checked on 52, background on 46"
    if i == 76 and n in ANCHORS:
        return [
            paragraph("[?]" + ANCHORS[n], True)
        ], "partial scan reading, rejected historical insertion chains"
    if i == 76 and n == 51:
        return [
            paragraph(
                "Im Falle eines Verkaufes\nVorkaufsrecht zu gleichen\nBedingungen wie {jeder}\nVerleger\n{Adresse von Acame}\n{Renner, Kupfer, Conto}\n{Wien, Puccini,}"
            )
        ], "pencil reading uncertain"
    if (
        role(i, n) in ("no_own_writing", "show_through", "background", "cover")
        or n in VIEWS[i]
    ):
        return [], "no separate transcription in visual review"
    return None, "retained v12, image classification only"


def main():
    if (
        sha(BASE / "manifest.json")
        != "e65b72dc8e5bcbaa9be5fa3c2ec63df1834f1c865880657e6a0f2425088ed636"
    ):
        raise ValueError("unexpected v12")
    manifest = read(BASE / "manifest.json")
    rows = manifest["objects"]
    if sha(LEDGER) != manifest["witnesses"]:
        raise ValueError("wrong ledger")
    with gzip.open(LEDGER, "rt", encoding="utf8") as f:
        evidence = json.load(f)["positions"]
    updates = {}
    observations = {}
    schema = ET.RelaxNG(ET.parse(RNG))
    for i, total in [(71, 54), (76, 60), (939, 427)]:
        k = f"o_szd.{i}"
        row = rows[k]
        if row["sequence"] != list(range(1, total + 1)):
            raise ValueError(k)
        root = parse(BASE / row["path"])
        if i == 71:
            agent(root)
        div = root.find(".//{*}body/{*}div")
        old = deepcopy(div)
        seen = observations[k] = {}
        batch = row.setdefault("reading_batch", {})
        for n in row["sequence"]:
            record = evidence[k][str(n)]
            digest = sha(Path(record["image"]))
            if digest != record["image_sha"]:
                raise ValueError((k, n))
            label = role(i, n)
            parts, source = intervention(i, n, old)
            pb, previous = section(div, n)
            if parts is not None:
                if (
                    not parts
                    and any("".join(p.itertext()).strip() for p in previous)
                    and (i, n) != (71, 36)
                ):
                    raise ValueError((k, n))
                for p in previous:
                    div.remove(p)
                for p in reversed(parts):
                    p.set("resp", "#agent")
                    pb.addnext(p)
            if n in VIEWS[i]:
                list(root.iter(T + "surface"))[n - 1].set(
                    "corresp", f"#surf_{VIEWS[i][n]}"
                )
            earlier = batch.get(str(n))
            batch[str(n)] = dict(
                sha=digest,
                scan=label,
                source=source
                if parts is not None or not earlier
                else earlier["source"],
            )
            seen[n] = dict(
                **batch[str(n)],
                parser_failure=any(
                    a[6] == "parser_failure" for a in record["witnesses"]
                ),
                accepted=None,
            )
        row.update(
            body="partial_agent",
            scan_review="Visual classification only. See visual-review.json and earlier readings in v12.",
        )
        root.find(
            ".//{*}projectDesc/{*}p"
        ).text = "Local scan classification and selected provisional readings. Prior version candidate-v12. No editorial acceptance."
        schema.assertValid(root)
        updates[k] = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    for row in rows.values():
        if sha(BASE / row["path"]) != row["sha256"]:
            raise ValueError(row["path"])
    DEST.mkdir()
    for k, row in rows.items():
        path = DEST / row["path"]
        path.parent.mkdir(exist_ok=True)
        with path.open("xb") as f:
            f.write(updates[k] if k in updates else (BASE / row["path"]).read_bytes())
        row["sha256"] = sha(path)
    write(DEST / "visual-review.json", observations)
    manifest["prior_collation"] = manifest.pop("collation")
    manifest.update(
        previous=sha(BASE / "manifest.json"),
        changed=sorted(updates),
        visual_review=sha(DEST / "visual-review.json"),
    )
    write(DEST / "manifest.json", manifest)
    write(DEST / "reading-leads.json", read(BASE / "reading-leads.json"))


def coverage():
    """Report each dimension separately, retaining the object and position for review."""
    from collections import Counter, defaultdict
    from validate_tei_review import pages

    manifest = read(DEST / "manifest.json")
    census = read(BASE / "page-evidence.json")["objects"]
    older = read(BASE / "witness-comparison.json")["positions"]
    if manifest["previous"] != sha(BASE / "manifest.json") or manifest[
        "witnesses"
    ] != sha(LEDGER):
        raise ValueError("input drift")
    with gzip.open(LEDGER, "rt", encoding="utf8") as f:
        records = json.load(f)["positions"]
    counts = defaultdict(Counter)
    details = {}
    for k, row in manifest["objects"].items():
        path = DEST / row["path"]
        if sha(path) != row["sha256"]:
            raise ValueError(path)
        doc = {str(p["n"]): p for p in pages(parse(path))}
        details[k] = {}
        for n, before in census[k]["positions"].items():
            entry = records[k][n]
            scan = row.get("reading_batch", {}).get(n, {}).get("scan", before["scan"])
            if before["tei"] == "no_pb":
                scan = "comparison_view"
            p = doc.get(n)
            label = (
                "no_pb"
                if not p
                else ("partial" if p["gaps"] else "present")
                if p["words"]
                else "gap"
                if p["gaps"]
                else "empty"
            )
            flags = ["total", "scan_" + scan, "tei_" + label]
            if p and "[?]" in " ".join(p["words"]):
                flags.append("literal_marker")
            if any(a[6] == "parser_failure" for a in entry["witnesses"]):
                flags.append("prior_parser_failure")
            if before["scan"] == "not_inspected_here" and before["tei"] in (
                "gap",
                "partial",
                "empty",
            ):
                flags.append("open_v12")
                if scan == "not_inspected_here":
                    flags.extend(
                        ["still_unclassified", "pending_" + older[k][n]["after"]]
                    )
                else:
                    flags.append("classified_now")
            for c in ("total", row["collection"]):
                counts[c].update(flags)
            details[k][n] = flags[1:]
    return dict(manifest=sha(DEST / "manifest.json"), counts=counts, positions=details)


if __name__ == "__main__":
    main()
    write(DEST / "scan-coverage.json", coverage())
