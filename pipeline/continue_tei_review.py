"""Build the isolated v7 reading set from fixed images and untouched v6 records."""

import hashlib
from lxml import etree as ET
from freeze_tei_inputs import OUT, read, sha, write, RNG
from audit_tei_layers import T, parse
from build_tei_review import agent

BASE = OUT / "candidate-v6"
NEXT = OUT / "candidate-v7"
DIGESTS = {
    1546: "62c9031094a2b8a32e9d097fc57698e0b384fc0f1f4496d45350b5499fe44965",
    1568: "967d769a462c49e4f8119bff13b6d28905abf03a11b43bbe0bfc17639c57799f",
    2664: "5c90f49bd70a3313dd1d880e2b0f255dc0a999bc5291f74092f92961c030d5a2",
    3400: "61666d977b4204f1e1b7d2782fd407696fee85a3eb808b4867e6f88badf09f79",
    3401: "74de057075fea84786565e7009a84f00fdd7f1d99ade42975c98c32e3e2429af",
    231: "594f6900e2bd226201b144c484b4be82fc63eccf4f2fedc9b01b60b26f1dad53",
    **dict.fromkeys(
        (179, 196, 197, 198),
        "fdd3ab412b5395b9443ac071e279db003d8eb8c7fababdae64ac5c7bb1ffb57d",
    ),
}
GAP = '<gap reason="untranscribed"/>'
TEXT = {
    1546: (
        '<persName ref="#SZDPER.1560">STEFAN ZWEIG</persName><lb/><placeName>SALZBURG</placeName>, Kapuzinerberg 5<lb/>'
        + GAP
        + 'Herrn<lb/>Dr. <persName ref="#SZDPER.435">Richard Friedenthal</persName><lb/><placeName>Berlin-Charlottenburg</placeName><lb/>Berlinerstrasse 147',
        '<placeName>Salzburg</placeName>, am <date when="1925-12-03">3.12. 1925</date><lb/>Lieber Herr Doktor!<lb/>Seien Sie mir nich böse, dass ich<lb/>mich nicht gemeldet habe. Ich war ver-<lb break="no"/>reist und habe zwischendurch noch eine<lb/>Komödie nach einem Motiv von <persName>Ben Jonson</persName><lb/>geschrieben, die Ihnen hoffentlich ge-<lb break="no"/>fallen wird. Wie steht es mit Ihrer Ar-<lb break="no"/>beit, wie mit dem geplanten Autoren-<lb break="no"/>buch, ist das schon im Gange?<lb/>Nur rasch dieses Lebenszeichen<lb/>von Ihrem<lb/><persName ref="#SZDPER.1560">Stefan Zweig</persName>',
    ),
    1568: (
        'bft = <persName ref="#SZDPER.435">richard friedental</persName><lb/>berlinerstrasse 147<lb/><placeName>charlottenburg</placeName> ='
        + GAP
        + 'bin dienstag mittags von zwei bis drei im hotel freute<lb/>mich sehr sie persoenlich oder telefonisch zu sprechen =<lb/>= <persName ref="#SZDPER.1560">stefan zweig</persName> <unclear>.+</unclear>'
        + GAP,
        None,
    ),
    2664: (
        '<placeName>Basel</placeName>, <date when="1937-03-31">Mittwoch, 31. März 1937</date>'
        + GAP
        + "National-Zeitung"
        + GAP
        + 'Abschied von <persName>John Drinkwater</persName><lb/>Von <persName ref="#SZDPER.1560">Stefan Zweig</persName> (<placeName>London</placeName>)<lb/>Abschiednehmen ist eine schwere Kunst, die das<lb/>Herz hartnäckig sich weigert zu erlernen; jedesmal<lb/>steht man mit neuer Beklommenheit vor einem neuen<lb/>Verlust.'
        + GAP
        + "die dichterische Atmosphäre noch",
        'vollkommener machte. Aber noch ein Besonderes er-<lb break="no"/>schütterte mich diesmal so sehr, und das war die letzte<lb/>Begegnung mit ihm, zwei Tage vor seinem Tod.'
        + GAP,
    ),
    3400: (
        "Über Mama:<lb/>ich sandte ihr Samstag Blumen und die" + GAP,
        "sie sich wie lange wir in der <placeName>Schweiz</placeName> gewesen<lb/>wären und warum ich nicht in <placeName>Lugano</placeName><lb/>sei"
        + GAP,
    ),
    3401: (
        "Die Pension ist vorläufig sehr angenehm."
        + GAP
        + "<date>14. Nov. 33</date>"
        + GAP
        + "Pension Atlanta"
        + GAP
        + "Lieber <persName>Stefan</persName>,"
        + GAP,
        GAP,
    ),
}


def amend(root, number):
    div = root.find(".//{*}body/{*}div")
    if [x.get("n") for x in div if x.tag == T + "pb"] != ["1", "2", "3"] or "".join(
        div.itertext()
    ).strip():
        raise ValueError(number)
    agent(root)
    target = 1 if number == 1568 else 2
    list(root.iter(T + "surface"))[2].set("corresp", f"#surf_{target}")
    div[:] = [x for x in div if x.tag == T + "pb"]
    for pb, text in zip(list(div)[:2], TEXT[number], strict=True):
        if text:
            pb.addnext(
                ET.fromstring(f'<p xmlns="{T[1:-1]}" resp="#agent">{text}</p>'.encode())
            )
    root.find(
        ".//{*}projectDesc/{*}p"
    ).text = f"Local provisional readings. Image 3 repeats image {target} with a colour scale. Review pending."


def main():
    digest = sha(BASE / "manifest.json")
    if digest != "4418d7da6eb27f93d0818208b2d9b9cc61b71da4dbb83046cea09c487e45759a":
        raise ValueError("unexpected baseline")
    manifest = read(BASE / "manifest.json")
    schema = ET.RelaxNG(ET.parse(RNG))
    updates = {}
    for oid, row in manifest["objects"].items():
        path = BASE / row["path"]
        if sha(path) != row["sha256"]:
            raise ValueError(path)
        n = int(oid.split(".")[1])
        if n not in DIGESTS:
            continue
        root = parse(path)
        files = [
            (path.parent / x.get("url")).resolve() for x in root.iter(T + "graphic")
        ]
        if n == 231:
            files = [
                (
                    path.parent
                    / root.find(
                        f".//{{*}}surface[@xml:id='surf_{i}']/{{*}}graphic",
                        {"xml": "http://www.w3.org/XML/1998/namespace"},
                    ).get("url")
                ).resolve()
                for i in range(162, 177)
            ]
        if (
            hashlib.sha256("".join(sha(x) for x in files).encode()).hexdigest()
            != DIGESTS[n]
        ):
            raise ValueError(oid)
        if n not in TEXT:
            continue
        if row["body"] != "szd-2":
            raise ValueError(oid)
        amend(root, n)
        schema.assertValid(root)
        row.update(
            body="partial_agent",
            scan_review="Provisional. See page-evidence.json. Colour target retained as scan position.",
        )
        updates[oid] = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    NEXT.mkdir()
    for oid, row in manifest["objects"].items():
        dest = NEXT / row["path"]
        dest.parent.mkdir(exist_ok=True)
        with dest.open("xb") as f:
            f.write(
                updates[oid] if oid in updates else (BASE / row["path"]).read_bytes()
            )
        row["sha256"] = sha(dest)
    manifest.update(previous=digest, changed=sorted(updates))
    write(NEXT / "manifest.json", manifest)
    write(NEXT / "reading-leads.json", read(BASE / "reading-leads.json"))


if __name__ == "__main__":
    main()
