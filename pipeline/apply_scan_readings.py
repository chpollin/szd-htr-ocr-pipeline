"""Apply the second local reading batch without merging records or replacing an editor's text."""

import hashlib
from copy import deepcopy
from lxml import etree as ET
from audit_tei_layers import T, parse
from build_tei_review import agent
from continue_tei_review import NEXT as BASE, DIGESTS
from freeze_tei_inputs import OUT, read, sha, write, RNG

DEST = OUT / "candidate-v9"
INPUT = OUT / "readings-v8.json"
COPIES = (179, 196, 197, 198)


def section(div, n):
    pb = div.find(f"{T}pb[@n='{n}']")
    if pb is None:
        raise ValueError(n)
    parts = []
    for x in pb.itersiblings():
        if x.tag == T + "pb":
            break
        parts.append(x)
    return pb, parts


def fill(div, n, parts):
    pb, old = section(div, n)
    if (
        len(old) != 1
        or len(old[0]) != 1
        or old[0][0].tag != T + "gap"
        or "".join(old[0].itertext()).strip()
    ):
        raise ValueError(("not a single gap", n))
    div.remove(old[0])
    for part in reversed(parts):
        part.set("resp", "#agent")
        pb.addnext(part)


def correct(div, number):
    changes = {
        11: [("Robespierre. LA,", "Robespierre. Là,")],
        12: [("dificils", "difficils"), ("Vous le dévoilez", "Vous le devoilez")],
        14: [
            ("pas celui de la concorde", "pas célui de la concorde"),
            ("passionnées", "passionées"),
        ],
        15: [("être celui dont ait", "être célui dont ait")],
    }
    if number == 198:
        changes[12].append(("angoisse d'épleptique", "angoise d'épleptique"))
        changes[13] = [("vierges de l'âme.", "vierges de l'esprit.")]
        changes[15].append(("nent lequel", "nent sur lequel"))
        changes[15].append(("on trouve de la place", "on touve de la place"))
    else:
        changes[11].extend(
            [
                ("vos meilleures pages", "vos meilleurs pages"),
                ("plusieurs années", "plusieures années"),
                ("Marie Thérèse", "Marie Therèse"),
                ("Marie Ane-", "Marie An-"),
            ]
        )
        changes[13] = [("a dû abandonner", "a dû abondonner")]
        changes[14].append(("leurs energies", "leurs énergies"))
    for n, edits in changes.items():
        _, parts = section(div, n)
        for old, new in edits:
            hits = [x for p in parts for x in p.iter(T + "lb") if old in (x.tail or "")]
            if len(hits) != 1:
                raise ValueError((number, n, old))
            hits[0].tail = hits[0].tail.replace(old, new)
            hits[0].getparent().set("resp", "#agent")

    for n, token in [
        (11, "An-"),
        (14, "géé"),
        (15, "espéir" if number == 198 else "espair"),
    ]:
        _, parts = section(div, n)
        hits = [x for p in parts for x in p.iter(T + "lb") if token in (x.tail or "")]
        if len(hits) != 1:
            raise ValueError((number, token))
        x = hits[0]
        before, after = x.tail.split(token, 1)
        x.tail = before
        mark = ET.Element(T + "unclear", reason="overwritten", resp="#agent")
        mark.text = token
        mark.tail = after
        x.addnext(mark)


def main():
    if (
        sha(BASE / "manifest.json")
        != "c06f2d1bd661037d7f0d3bfbf0addea7ad4506386d9f0cc2e28b483301c5c53f"
        or sha(INPUT)
        != "fe9e7e0926e0942c3627dcc987a05fc0f1c3b834af6c4f41d969a4ebfb062629"
    ):
        raise ValueError("input drift")
    batch = read(INPUT)
    manifest = read(BASE / "manifest.json")
    rows = manifest["objects"]
    schema = ET.RelaxNG(ET.parse(RNG))
    updates = {}
    for number in [198, 197, 196, 179, *map(int, batch)]:
        oid = f"o_szd.{number}"
        row = rows[oid]
        path = BASE / row["path"]
        if row["body"] not in ("szd-2", "gap") or row.get("baseline", {}).get(
            "recorded_review"
        ) not in (None, "unreviewed"):
            raise ValueError((oid, row.get("baseline", {}).get("recorded_review")))
        root = parse(path)
        div = root.find(".//{*}body/{*}div")
        agent(root)
        files = {
            int(x.get("{http://www.w3.org/XML/1998/namespace}id").split("_")[1]): (
                path.parent / x.find(T + "graphic").get("url")
            ).resolve()
            for x in root.iter(T + "surface")
            if x.find(T + "graphic") is not None
        }
        evidence = {}
        if number in COPIES:
            if (
                hashlib.sha256(
                    "".join(sha(files[i]) for i in range(1, 16)).encode()
                ).hexdigest()
                != DIGESTS[number]
            ):
                raise ValueError(oid)
            if number in (198, 197):
                correct(div, number)
            if number == 196:
                # The type from the next sheet shows through on this line.
                lines = [x for p in section(div, 6)[1] for x in p.iter(T + "lb")]
                a, b = [
                    x
                    for x in lines
                    if any(
                        y in (x.tail or "")
                        for y in (
                            "philosophique. Après nous identifions",
                            "personnage, à ce que faut-il-dire",
                        )
                    )
                ]
                a.tail = a.tail.replace(
                    "philosophique. Après nous identifions un pick-pochet. Curieux",
                    "philosophique.",
                )
                b.tail = b.tail.replace(
                    "personnage, à ce que faut-il-dire", "Que faut-il-dire"
                )
                for line in (a, b):
                    line.getparent().set("resp", "#agent")
                evidence[6] = dict(
                    sha=sha(files[6]), scan="text", source="own, show-through excluded"
                )
            if number == 198:
                donor = div
            for i in range(10, 16):
                evidence[i] = dict(sha=sha(files[i]), scan="text", source="own")
                if number in (179, 196) or (number == 197 and i == 10):
                    fill(div, i, deepcopy(section(donor, i)[1]))
                    evidence[i]["source"] = "o_szd.198 same scan, provisional"
        else:
            for index, a in batch[str(number)].items():
                n = int(index)
                if sha(files[n]) != a["sha"]:
                    raise ValueError((oid, n))
                parts = []
                text = a["text"]
                if text is not None:
                    text = (
                        text.replace("~", '<gap reason="untranscribed"/>')
                        .replace("-\n", '-<lb break="no"/>')
                        .replace("\n", "<lb/>")
                    )
                    parts = [ET.fromstring(f'<p xmlns="{T[1:-1]}">{text}</p>'.encode())]
                fill(div, n, parts)
                role = (
                    "text"
                    if text
                    else "blank"
                    if number in (231, 939)
                    else "show_through"
                )
                if (number, n) in {(937, 3), (202, 13), (209, 5)}:
                    role = f"colour_view_of_{n - 1}"
                    list(root.iter(T + "surface"))[n - 1].set(
                        "corresp", f"#surf_{n - 1}"
                    )
                if number == 937 and n == 2:
                    role = "partly_covered"
                evidence[n] = dict(sha=a["sha"], scan=role, source="local reading")
            if number == 937:
                evidence[1] = dict(
                    sha=sha(files[1]), scan="picture", source="local reading"
                )
        row.update(
            body="partial_agent",
            reading_batch=evidence,
            scan_review="Provisional. See reading_batch. No editorial acceptance.",
        )
        root.find(
            ".//{*}projectDesc/{*}p"
        ).text = "Local scan review. Selected passages only. Prior readings preserved in candidate-v7."
        schema.assertValid(root)
        updates[oid] = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    for row in rows.values():
        if sha(BASE / row["path"]) != row["sha256"]:
            raise ValueError(row["path"])
    DEST.mkdir()
    for oid, row in rows.items():
        target = DEST / row["path"]
        target.parent.mkdir(exist_ok=True)
        with target.open("xb") as f:
            f.write(
                updates[oid] if oid in updates else (BASE / row["path"]).read_bytes()
            )
        row["sha256"] = sha(target)
    manifest.update(
        previous=sha(BASE / "manifest.json"),
        changed=sorted(updates),
        reading_input=sha(INPUT),
    )
    write(DEST / "manifest.json", manifest)
    write(DEST / "reading-leads.json", read(BASE / "reading-leads.json"))


if __name__ == "__main__":
    main()
