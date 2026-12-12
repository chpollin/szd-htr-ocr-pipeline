"""Rebind selected v9 readings after visual collation. Never update a source."""

import gzip
import json
import re
import subprocess
from copy import deepcopy
from pathlib import Path
from lxml import etree as ET
from apply_scan_readings import section
from audit_tei_layers import T, parse
from build_tei_review import agent
from freeze_tei_inputs import OUT, ROOT, read, sha, write, RNG
from reconcile_witnesses import V9, ED, digest

DEST = OUT / "candidate-v12"
LEDGER = OUT / "witnesses-v9b.json.gz"
BLOBS = {
    76: "e46fa488549a2098c954ce66115ad1cf1bdcfa81",
    77: "0d7779beeb489f8d200e605148946693e6992fc8",
    143: "c1bd3828424e45f61aca4fb756fa2950e1e8d7b4",
    170: "85051bb5515b7ad56424e70a592e620535c2de19",
    1418: "d514cb697c53ed6b085c9dab45bf71c2a888ff06",
}
PREFIX = {
    121: "Belegexemplare.",
    1879: "26",
    2491: "Liebesbriefe",
    2302: "Zürich, im Dezember.",
    2314: "Nr. 3433",
    2309: "Presse“.)",
    311: "gewisser massen",
}
# Pairs are historical page number and observed image position, not a global offset.
PAIRS = {
    268: list(
        zip(
            [75, 77, 81, 83, 85, 87, 89],
            [301, 303, 311, 313, 315, 317, 319],
            strict=True,
        )
    ),
    2213: [(2, 3), (3, 4)],
    2743: [(3, 4)],
    2574: [(n, n + 1) for n in range(2, 41, 2)],
    315: [(n, n + 1) for n in range(122, 133)],
    351: [
        (121, 121),
        (121, 123),
        (123, 125),
        (125, 127),
        (141, 142),
        *((n, n + 1) for n in range(142, 159, 2)),
        (181, 182),
        *((n, n + 2) for n in [*range(182, 201, 2), *range(222, 229, 2)]),
        (232, 233),
    ],
}
VERSO = {
    2574: range(2, 43, 2),
    351: [141, *range(144, 159, 2), *range(161, 231, 2)],
    1418: [4],
}
COLOUR = {
    2574: {43: 41},
    315: {134: 126, 135: 127},
    351: {234: 233},
    2743: {5: 4},
    2213: {5: 4},
    1418: {5: 3},
    170: {3: 1},
}
HISTORY = {
    76: [*range(6, 35), *range(40, 55), 58],
    77: [*range(28, 38), 91],
    143: range(161, 181),
    170: [1],
    1418: [2, 3],
}
SUSPECT = {42, 45, 48, 50, 52, 53, 54}


def paragraph(text, partial=False):
    p = ET.Element(T + "p")
    for s in re.split(r"(\n|~~[^~\n]+~~|\{[^}\n]+\}|\[\?\])", text):
        if not s:
            continue
        if s == "\n":
            ET.SubElement(p, T + "lb")
        elif s == "[?]":
            ET.SubElement(p, T + "gap", reason="untranscribed")
        elif s.startswith("~~") and s.endswith("~~"):
            ET.SubElement(p, T + "unclear", reason="reading").text = s[2:-2]
        elif s.startswith("{") and s.endswith("}"):
            ET.SubElement(p, T + "unclear", reason="reading").text = s[1:-1]
        elif len(p):
            p[-1].tail = (p[-1].tail or "") + s
        else:
            p.text = (p.text or "") + s
    if partial:
        ET.SubElement(p, T + "gap", reason="untranscribed")
    return p


def typescript(n, s):
    if n == 303:
        s = s.replace("~~bei~~", "{deletion}")
    if n == 311:
        s = s.replace("~~feheiratet~~ {geheiratet}", "{g}eheiratet")
    if n == 315:
        s = (
            s.replace("\nerbärmlich\nbrennenden", "\nbrennenden")
            .replace("~~erbärmlich~~", "{erbärmlich}")
            .replace("hat ja so", "hat {ja} so")
        )
    if n == 317:
        s = s.replace('"Sehr schön" stösst', '"Sehr schön" {stösst}')
    p = paragraph(s)
    for x in list(p.iter(T + "unclear")):
        if x.text not in ("deletion", "erbärmlich", "ja", "stösst"):
            continue
        val = x.text
        x.clear(keep_tail=True)
        if val == "ja":
            x.tag = T + "add"
            x.set("place", "above")
        else:
            x.tag = T + "del" if val == "deletion" else T + "subst"
            ET.SubElement(
                x if val == "deletion" else ET.SubElement(x, T + "del"),
                T + "gap",
                reason="overwritten",
            )
            if val == "deletion":
                continue
            x = ET.SubElement(x, T + "add", place="above")
        x.text = val
    return p


def extract(raw, number):
    prefix = raw.split('"transcription": "', 1)[1]
    end = PREFIX[number]
    j = prefix.index(end, 15 if number == 2491 else 0) + len(end)
    return json.loads('"' + prefix[:j] + '"').removeprefix("rennuv.\n")


def historical_text(i, n, s):
    if i == 143:
        header = (
            "Sprache   Anfrage   Autorisation   Abschluß   Anmerkungen"
            if n % 2
            else "Sprache   Verleger   Auflage   Übersetzer   Bezahlung\nAngabe   Fälligkeit   Endgültig"
        )
        return (
            header
            + "\nFranzösisch\nEnglisch\nAmerikanisch\nRussisch\nItalienisch\nSpanisch\nSchwedisch\nNorwegisch\nHolländisch\nPolnisch\nUngarisch\nFILM"
        )
    if i == 1418:
        return (
            "SALZBURG\nKAPUZINERBERG 5"
            if n == 2
            else s.replace("19. April", "19.April")
        )
    if i == 170:
        return s.replace("∴ ∴", "{∴ ∴}") + "\nM. MUNK, WIEN."
    if i == 77:
        s = s.replace(
            "Das Schiff geht [?] Tag, gut und still.",
            "Das Schiff geht (erster Tag) gut und still.",
        )
        return (
            "{Cordova}"
            if n == 91
            else s.replace("Mittwoch 30 Abends.", "Mittwoch 30 Abfahrt.")
        )
    if n == 47:
        s = s.replace("24894", "24094").replace("Mazzuchelli", "Mazzuchetti")
    if n == 51:
        s = s.replace("wie einer", "wie {jeder}")
    return s.split("{eingefügt}")[0].strip()


def main():
    with gzip.open(LEDGER, "rt", encoding="utf8") as f:
        evidence = json.load(f)
    if evidence["manifest"] != sha(V9 / "manifest.json"):
        raise ValueError("manifest drift")
    manifest = read(V9 / "manifest.json")
    rows = manifest["objects"]
    inputs = {a["sha"] for a in evidence["files"]}
    updates = {}
    changes = {}
    schema = ET.RelaxNG(ET.parse(RNG))
    for i in sorted({*PAIRS, *PREFIX, *HISTORY, 3516}):
        oid = f"o_szd.{i}"
        row = rows[oid]
        if (
            row["body"] != "szd-2"
            or row.get("reading_batch")
            or (
                row.get("baseline", {}).get("recorded_review")
                not in (None, "unreviewed")
                and i != 2213
            )
        ):
            raise ValueError(oid)
        root = parse(V9 / row["path"])
        agent(root)
        div = root.find(".//{*}body/{*}div")
        old = deepcopy(div)
        records = evidence["positions"][oid]
        batch = {}
        changes[oid] = {}
        if i in BLOBS:
            raw = subprocess.check_output(
                ["git", "-C", str(ROOT), "cat-file", "blob", BLOBS[i]]
            )
        elif i == 3516:
            raw = (ED / "transcripts/SZ-AAL_L10_p008.md").read_bytes()
        else:
            (path,) = (ROOT / "results").glob(f"*/{oid}_gemini*preview.json")
            raw = path.read_bytes()
        if digest(raw) not in inputs:
            raise ValueError(("input drift", i))
        data = json.loads(raw)["result"] if i != 3516 else {}

        def put(n, parts, source, role="text"):
            item = records[str(n)]
            if (
                n in batch
                or not item["image"]
                or sha(Path(item["image"])) != item["image_sha"]
            ):
                raise ValueError((oid, n))
            pb, previous = section(div, n)
            if item["current_chars"] and i not in PAIRS:
                raise ValueError(("protected text", oid, n))
            for x in previous:
                div.remove(x)
            for x in reversed(parts):
                x.set("resp", "#agent")
                pb.addnext(x)
            if role.startswith("colour_view_of_"):
                list(root.iter(T + "surface"))[n - 1].set(
                    "corresp", "#surf_" + role.split("_")[-1]
                )
            batch[n] = dict(sha=item["image_sha"], scan=role, source=source)
            changes[oid][n] = dict(
                **batch[n],
                before=item["tei"],
                baseline=row["sha256"],
                input_sha=digest(raw),
                accepted=None,
            )

        def page(number, occurrence=0):
            j, x = [(j, x) for j, x in enumerate(data["pages"]) if x["page"] == number][
                occurrence
            ]
            return x["transcription"], f"result.pages[{j}]"

        for a, b in PAIRS.get(i, []):
            s, src = page(a, int(i == 351 and b == 123))
            if records[str(a)]["current_chars"]:
                parts = section(old, a)[1]
                src = f"v9 pb {a}"
            else:
                if i == 268:
                    s = s.replace("Herfehren", "Herfahren").replace(
                        "aber rasch, nur rasch!", "aber nur rasch, nur rasch!"
                    )
                if i == 268 and b == 315:
                    s = s.replace("ein bisschen", "ein bischen")
                if not s.strip():
                    raise ValueError((oid, b))
                parts = [paragraph(s)]
            if i == 268:
                parts = [typescript(b, s)]
                src += " with scan corrections"
            if i == 351 and b == 233:
                parts = [
                    paragraph(
                        "Der begrabene Leuchter\nÜbersetzer {Ch. Brancarz}\n{Castelli 383 2cp}\nBuenos Aires\n{Jiddisch: D. begrabene Leuchter}"
                    )
                ]
                src += " with scan corrections"
            elif i in (351, 2574) and any(t in s for t in ("~~", "{")):
                if any(
                    x.tag not in (T + "p", T + "lb", T + "unclear", T + "gap")
                    for part in parts
                    for x in part.iter()
                ):
                    raise ValueError((oid, b))
                parts = [paragraph(s.replace("{ps}", "[?]"))]
                src = page(a, int(i == 351 and b == 123))[1] + " provisional markup"
            if i == 351 and b in (123, 125, 127):
                parts.insert(0, paragraph(str((b + 1) // 2)))
                src += " with folio from scan"
            put(b, parts, src)
        if i == 170:
            put(2, [], "visual collation", "blank")
        if i == 315:
            put(
                122,
                [
                    paragraph(
                        "Siehe Rückseite\nIch:\nName: (eigenhändig) Zweig\nStand: für Zweig: {L. Altman}[?]\nWohnung bzw. Wohnort: Hotel Be[?]\nhabe (Titel und Band) Weiss: Calvin, S[?]"
                    )
                ],
                "left half from scan",
            )
        for n in {
            2213: [2],
            2743: [3],
            268: [75, 77, 81, 83, 85, 87, 89],
            351: [*range(162, 181, 2), *range(204, 221, 2)],
        }.get(i, []):
            put(
                n,
                [paragraph("", True)],
                "text visible, historical sequence displaced",
                "text_untranscribed",
            )
        for n in VERSO.get(i, []):
            put(n, [], "visual collation", "show_through")
        if i == 351:
            put(232, [], "cover", "cover")
        if i == 351:
            put(
                222,
                [paragraph("", True)],
                "printed p.112, no reliable reading",
                "text_untranscribed",
            )
        for n, a in COLOUR.get(i, {}).items():
            put(n, [], "visual collation", f"colour_view_of_{a}")
        if i in PREFIX:
            txt = extract(data["raw"], i)
            if i == 1879:
                txt += "\nTHE\nMARIENBAD\nELEGY\nSeptember 5, 1823."
            if i == 2309:
                txt = "[?]\n" + txt
            if i == 2302:
                txt = txt.replace("1918\n", "1918.\n")
            if i == 2314:
                txt = (
                    txt.replace("WIEN, DONNERSTAG", "Wien, Donnerstag")
                    .replace("DEZEMBER", "Dezember")
                    .replace("3433", "{3433}")
                )
            p = paragraph(txt, i != 121)
            if i == 121:
                for place in ["London", "Warschau"]:
                    ET.SubElement(p, T + "lb")
                    ET.SubElement(p, T + "gap", reason="untranscribed").tail = (
                        "\n" + place + ", den . . . ."
                    )
            put(1, [p], "result.raw prefix and image collation")
        if i == 3516:
            s = (
                raw.decode()
                .replace("\r\n", "\n")
                .split("[…:verdeckt]\n")[1]
                .strip()
                .replace("Hampstead", "{Hampstead}")
            )
            p = paragraph(s)
            put(8, [p], "SZ-AAL_L10_p008.md, separate background leaf excluded")
        for n in HISTORY.get(i, []):
            s, src = page(n)
            if not s or i == 76 and n in SUSPECT:
                continue
            val = historical_text(i, n, s)
            if not val:
                continue
            partial = (
                i == 1418
                and n == 2
                or i == 76
                and ("{eingefügt}" in s or n <= 26)
                or i == 77
                and n != 91
            )
            source = BLOBS[i] + " " + src + " with scan corrections"
            if i == 1418 and n == 2:
                source = "scan only, historical reading rejected"
            if i == 76 and n == 49:
                val = val.replace("Portng.", "Portug.")
            if i == 76 and n == 40:
                val = val.replace("Alfred", "{Alfred}")
            p = paragraph(val, partial)
            if i == 76 and n in (40, 41):
                for el in p.iter(T + "unclear"):
                    if el.text in ("Dienstag", "Alfred"):
                        el.attrib.clear()
                        el.tag = T + "del" if n == 40 else T + "hi"
                        if n == 41:
                            el.set("rend", "underline")
            put(n, [p], source)
        row.update(
            body="partial_agent",
            reading_batch=batch,
            scan_review="Provisional alignment. Prior decisions remain scoped to their original versions.",
        )
        root.find(
            ".//{*}projectDesc/{*}p"
        ).text = "Local witness collation against scans. Wording and annotations remain provisional. Previous readings in candidate-v9."
        schema.assertValid(root)
        updates[oid] = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    for row in rows.values():
        if sha(V9 / row["path"]) != row["sha256"]:
            raise ValueError(row["path"])
    DEST.mkdir()
    for oid, row in rows.items():
        target = DEST / row["path"]
        target.parent.mkdir(exist_ok=True)
        with target.open("xb") as f:
            f.write(updates[oid] if oid in updates else (V9 / row["path"]).read_bytes())
        row["sha256"] = sha(target)
    write(DEST / "collation.json", changes)
    manifest.update(
        previous=sha(V9 / "manifest.json"),
        changed=sorted(updates),
        witnesses=sha(LEDGER),
        collation=sha(DEST / "collation.json"),
    )
    write(DEST / "manifest.json", manifest)
    write(DEST / "reading-leads.json", read(V9 / "reading-leads.json"))


if __name__ == "__main__":
    main()
