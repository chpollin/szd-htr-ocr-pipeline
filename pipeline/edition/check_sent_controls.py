"""Compare sent dates with source entries and expose risky address selectors."""

import re
import sys
from collections import Counter
from audit_tei_layers import T, parse
from freeze_tei_inputs import OUT, CAT, sha, read, write


def dates(a):
    return [
        (x.get("{http://www.w3.org/XML/1998/namespace}lang"), x.get("when"), x.text)
        for x in a.findall(T + "date")
        if x.get("when")
    ]


def inspect(folder):
    counts = Counter()
    records = []
    for oid, row in read(folder / "manifest.json")["objects"].items():
        path = folder / row["path"]
        if sha(path) != row["sha256"]:
            raise ValueError(oid)
        for a in parse(path).iter(T + "correspAction"):
            if a.get("type") != "sent":
                continue
            counts["sent"] += 1
            issues = []
            values = dates(a)
            if a.find(T + "address") is not None:
                issues.append("address_under_sent")
            if any(
                x.get("type") == "postmark"
                and x.text
                and any(c.isdigit() for c in x.text)
                and not any(c.isalpha() for c in x.text)
                for x in a.findall(T + "placeName")
            ):
                issues.append("numeric_postmark_place")
            matches = []
            iso = [
                v
                for _, v, _ in values
                if re.fullmatch(r"[0-9]{4}(?:-[0-9]{2}){0,2}", v)
            ]
            if len({len(v) for v in iso}) > 1:
                issues.append("date_precision")
                for name, key, _ in row["catalogue"]:
                    source = CAT / name
                    for obj in parse(source).xpath("//*[@xml:id=$key]", key=key):
                        for action in obj.iter(T + "correspAction"):
                            if action.get("type") == "sent" and dates(action) == values:
                                matches.append(
                                    [name, key, action.sourceline, sha(source)]
                                )
            if issues:
                counts.update(issues)
                records.append(
                    dict(
                        oid=oid,
                        line=a.sourceline,
                        flags=issues,
                        dates=values,
                        date_source_matches=matches,
                    )
                )
    write(
        folder / "sent-controls.json",
        dict(manifest=sha(folder / "manifest.json"), counts=counts, records=records),
    )
    print(counts)


if __name__ == "__main__":
    inspect(OUT / sys.argv[1])
