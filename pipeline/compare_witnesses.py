"""Compare v9 and isolated successor on identical image positions, including non-pb views."""

import gzip
import json
from collections import Counter, defaultdict
from rebind_witnesses import V9, LEDGER, DEST, read, sha, write, SUSPECT
from validate_tei_review import pages
from audit_tei_layers import parse

VIEWS = {1338: (3, 1), 1475: (3, 1), 2780: (3, 2), 3528: (2, 1)}
DISMISSED = {
    66: "cover or endpaper, text on 5 and 7",
    71: "composite, historical text repeats 46, slip open",
    72: "colour view of 38",
    77: "edge of 29",
    105: "show-through or colour view",
    1383: "colour view of 1",
    143: "empty marker only",
    149: "empty marker or emblem",
    174: "empty marker or show-through",
    194: "empty marker or show-through",
    2219: "show-through",
    2229: "show-through",
    3375: "previously removed, show-through",
}


def compare():
    with gzip.open(LEDGER, "rt", encoding="utf8") as f:
        e = json.load(f)
    manifest = read(DEST / "manifest.json")
    if manifest["witnesses"] != sha(LEDGER) or manifest["previous"] != sha(
        V9 / "manifest.json"
    ):
        raise ValueError("unmatched evidence")
    counts = defaultdict(Counter)
    details = {}
    changes = read(DEST / "collation.json")
    before = read(V9 / "manifest.json")["objects"]
    for k, row in manifest["objects"].items():
        i = int(k.split(".")[1])
        path = DEST / row["path"]
        if sha(path) != row["sha256"] or row["sequence"] != before[k]["sequence"]:
            raise ValueError(k)
        after = {p["n"]: p for p in pages(parse(path))}
        details[k] = {}
        for n in row["sequence"]:
            x = e["positions"][k][str(n)]
            edit = changes.get(k, {}).get(str(n))
            p = after.get(n)
            old = bool(x["current_chars"])
            new = bool(p and p["words"])
            flags = ["positions", "in_" + x["state"]]
            if old:
                flags.append("before_text")
            if new:
                flags.append("after_text")
            if old != new:
                if not edit:
                    raise ValueError((k, n))
                flags.append("added" if new else "vacated")
            if x["flagged"]:
                flags.append("flagged")
                if old:
                    flags.append("flagged_before_text")
                if new:
                    flags.append("flagged_after_text")
                if edit:
                    flags.append("flagged_examined")
            status = x["state"]
            if not p:
                if VIEWS[i][0] != n or x["tei"] != "no_pb":
                    raise ValueError((k, n))
                status = f"colour view of {VIEWS[i][1]}, no independent text"
                flags.append("after_no_pb")
            elif edit:
                status = edit["scan"]
                if new:
                    status = "partial" if p["gaps"] else "reading_pending_review"
                    if x["flagged"]:
                        flags.append("flagged_" + status)
                flags.append("examined")
            elif x["state"] == "text_candidate":
                status = (
                    "unreliable markup, review"
                    if i == 76 and n in SUSPECT
                    else DISMISSED[i]
                )
            elif x["state"] == "unresolved":
                hints = {a[6] for a in x["witnesses"] if a[6]}
                if "uncertainAlignment" in hints:
                    status = "unresolved_alignment"
                elif "untranscribed" in hints:
                    status = "declared_untranscribed"
                elif not hints:
                    status = "missing_reading_or_role"
                else:
                    status = "no_reading_role_unverified"
            if new and p["gaps"]:
                flags.append("partial_after")
            flags.append("out_" + status)
            details[k][str(n)] = dict(
                before=x["state"], after=status, flagged=x["flagged"], has_text=new
            )
            for c in ("total", row["collection"]):
                counts[c].update(flags)
    return dict(manifest=sha(DEST / "manifest.json"), counts=counts, positions=details)


if __name__ == "__main__":
    result = compare()
    write(DEST / "witness-comparison.json", result)
    for k, r in result["counts"].items():
        print(k, {a: b for a, b in r.items() if not a.startswith(("out_", "in_"))})
