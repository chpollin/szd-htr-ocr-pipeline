"""Apply image-bound changes to an isolated successor of the frozen v4 snapshot."""

import os
from pathlib import Path
from copy import deepcopy
from collections import defaultdict
from lxml import etree as ET
from freeze_tei_inputs import OUT, read, sha, write, RNG
from audit_tei_layers import T, ID, parse
from build_tei_review import agent
from validate_tei_review import pages

V4 = OUT / "candidate-v4"
CANDIDATE = OUT / "candidate-v6"
READINGS = {
    "o_szd.2373": (
        "fb16930b5e0806017fee62838ad1679053811c4507ac9979ff1d3f87ed47ff49",
        '† <persName ref="#SZDPER.1200">Peter Rosegger</persName>.<lb/>Von <persName ref="#SZDPER.1560">Stefan Zweig</persName>.<lb/><placeName>Graz</placeName>, <date>26. Juni</date>.',
    ),
    "o_szd.2376": (
        "69b2a6b41fe7c6fbcc72027b3012a4e41a687d34004fa649463d05c00f3535b0",
        'Literaturblatt.<lb/>Ein Hiob von heute.<lb/>(<persName>Josef Roth</persName>: „Hiob“, Roman, <orgName>Gustav Kiepenheuer Verlag</orgName><lb/><date when="1930">1930</date>.)<lb/>Von <persName ref="#SZDPER.1560">Stefan Zweig</persName>.',
    ),
    "o_szd.2611": (
        "6b15b1a3e43980535cc9d3b737b5b8537c9f25524b9737bce6b063c45a5fc645",
        "Feuilleton.<lb/>Der Triumph der Trägheit.",
    ),
    "o_szd.3450": (
        "96e2cb4f4b8b615ed2875461bc6ab9b94aca85a1415cb9e6572910740dfd0815",
        '<date when="1937-06-04" cert="low">4. Juni 37</date><lb/>Lieber <persName>Stefan</persName>,',
    ),
}


def partial(root, text):
    div = root.find(".//{*}body/{*}div")
    if div[0].get("n") != "1" or div[1][0].get("reason") != "untranscribed":
        raise ValueError("unexpected page state")
    agent(root)
    div[1] = ET.fromstring(
        f'<p xmlns="{T[1:-1]}" resp="#agent">{text}<gap reason="untranscribed"/></p>'.encode()
    )


def bind(root, folder, row, n, file, evidence):
    surface = list(root.iter(T + "surface"))[n - 1]
    if surface.get(ID) != f"surf_{n}" or surface.find(T + "graphic") is not None:
        raise ValueError(n)
    surface[:] = []
    ET.SubElement(
        surface, T + "graphic", url=Path(os.path.relpath(file, folder)).as_posix()
    )
    row["restored"][str(n)] = dict(file=str(file), sha=sha(file), evidence=evidence)


def recover96(root, folder, row, images):
    source = read(OUT / "ingest-v1.json")["by_id"]["o_szd.231"][0]
    book = Path(source["source"])
    if sha(book) != source["sha"] or parse(book).findtext("{*}idno") != "o:szd.231":
        raise ValueError(book)
    for i, entry in enumerate(source["pages"][:187]):
        if i != 95 and sha(Path(images[i])) != entry["sha"]:
            raise ValueError(i)
    p = Path(source["pages"][95]["file"])
    if sha(p) != "ae1c1cb1fad57cb295454334366a0b59a7641184870487274c99b7a07472bfd1":
        raise ValueError(p)
    bind(
        root,
        folder,
        row,
        96,
        p,
        "W43 same PID, 186 other positions agree through scan 187. Do not shift 193-195.",
    )


def donor_leads(rows, docs, stats):
    leads = defaultdict(list)
    for digest, group in read(V4 / "overlaps.json")["images"].items():
        for k, n in group:
            if stats[k]["text_pages"]:
                continue
            for other, j in group:
                if other == k or not stats[other]["text_pages"]:
                    continue
                page = next(
                    (x for x in pages(parse(V4 / rows[other]["path"])) if x["n"] == j),
                    None,
                )
                if not page or not page["words"]:
                    continue
                text = " ".join(page["words"])
                if any(
                    sha(Path(docs[oid]["images"][i - 1])) != digest
                    for oid, i in [(k, n), (other, j)]
                ):
                    raise ValueError(digest)
                leads[k].append(
                    dict(
                        position=n,
                        source=other,
                        source_page=j,
                        digest=digest,
                        text=text,
                        placeholder=text == "[Text in Hindi, gedruckt]",
                    )
                )
    return leads


def main():
    manifest = read(V4 / "manifest.json")
    rows = manifest["objects"]
    if (
        sha(V4 / "manifest.json")
        != "ddfc2f03e25c9a86be76ddb5c745b303f8185dd4633cad37bfc2acfc091aff1c"
    ):
        raise ValueError("v4 changed")
    docs = read(V4 / "review.json")["documents"]
    stats = read(V4 / "validation-v2.json")
    decode = read(V4 / "decode.json")["images"]
    leads = donor_leads(rows, docs, stats)
    schema = ET.RelaxNG(ET.parse(RNG))
    output = {}
    for k, row in rows.items():
        path = V4 / row["path"]
        if sha(path) != row["sha256"]:
            raise ValueError(path)
        root = parse(path)
        images = docs[k]["images"]
        folder = (CANDIDATE / row["path"]).parent
        reason = None
        if k == "o_szd.231":
            recover96(root, folder, row, images)
            reason = "Restored from the same PID at position 96."
        if k in READINGS:
            digest, text = READINGS[k]
            if sha(Path(images[0])) != digest:
                raise ValueError(k)
            partial(root, text)
            row["body"] = "partial_agent"
            row["scan_review"] = (
                "Opening lines only. Two agent readings. Normalized century on 3450 from catalogue. No personal identity inferred from a salutation."
            )
            reason = row["scan_review"]
        if k == "o_szd.1475":
            if not all(
                sha(Path(x)) == sha(Path(y))
                for x, y in zip(images, docs["o_szd.1338"]["images"], strict=True)
            ):
                raise ValueError(k)
            if row["baseline"]["recorded_review"] != "agent_verified":
                raise ValueError("preserve later editorial decisions")
            agent(root)
            other = parse(V4 / rows["o_szd.1338"]["path"])
            root.replace(root.find(T + "text"), deepcopy(other.find(T + "text")))
            list(root.iter(T + "surface"))[2].set("corresp", "#surf_1")
            row["body"] = "agent"
            root.find(".//{*}body/{*}div").set("n", k)
            row["alternate_view"] = 3
            row["scan_review"] = (
                "Reused provisional reading of 1338 after full scan equality. Currency uncertain. Earlier layout retained in v4."
            )
            reason = row["scan_review"]
        if k == "o_szd.672":
            # Proposed visual witness only. The original catalogue PID remains unchanged.
            if "SZ-SAM/AK.226" not in "".join(root.itertext()):
                raise ValueError(k)
            for i, (p, digest) in enumerate(
                zip(
                    docs["o_szd.517"]["images"],
                    [
                        "0eefa75d57dc425e10aab92579f4cbeb78220c8f02df8aab53708807425ee3a0",
                        "4f5562067600861cf33480d252e9d3df8d8bea37a006286885cd04e0b5e5e09c",
                        "ef7cebd15fae1786834bf94304f6437f4df51669a9257efea1eba44ffd92316d",
                    ],
                    strict=True,
                ),
                1,
            ):
                if sha(Path(p)) != digest:
                    raise ValueError(p)
                row.setdefault("comparison_only", []).append(
                    dict(oid="o_szd.517", position=i, sha=digest)
                )
                surface = list(root.iter(T + "surface"))[i - 1]
                surface.find(
                    T + "desc"
                ).text = f"Image unavailable. Compare o:szd.517, scan {i}. Object identity unresolved."
            # Keep unavailable images distinct from a link to a comparison object.
            row["scan_review"] = (
                "Compare 517 by shelfmark, date, page roles and the caption in the catalogue. The text of 517 has not been attributed to 672."
            )
            reason = row["scan_review"]
        for i, p in enumerate(images, 1):
            if p and "error" in decode[p]:
                surface = list(root.iter(T + "surface"))[i - 1]
                if sha(Path(p)) != decode[p]["sha"]:
                    raise ValueError(p)
                surface[:] = []
                ET.SubElement(
                    surface, T + "desc"
                ).text = "Undecodable source. Position retained."
                row.setdefault("unreadable", {})[str(i)] = decode[p]["sha"]
                reason = "Image decoder failed on backup and identical ingest copy."
        if reason:
            if row["body"] == "editor":
                raise ValueError(k)
            root.find(
                ".//{*}projectDesc/{*}p"
            ).text = f"Local review only. Body: {row['body']}. {reason}"
            schema.assertValid(root)
            output[k] = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    CANDIDATE.mkdir()
    for k, row in rows.items():
        target = CANDIDATE / row["path"]
        target.parent.mkdir(exist_ok=True)
        with target.open("xb") as f:
            f.write(output[k] if k in output else (V4 / row["path"]).read_bytes())
        row["sha256"] = sha(target)
    manifest["previous"] = sha(V4 / "manifest.json")
    manifest["changed"] = sorted(output)
    write(CANDIDATE / "manifest.json", manifest)
    write(CANDIDATE / "reading-leads.json", leads)
    print(sorted(output), {k: len(v) for k, v in leads.items()})


if __name__ == "__main__":
    main()
