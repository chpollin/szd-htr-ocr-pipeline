"""Inventory local transcription witnesses against fixed physical slots, before borrowing text."""

import csv
import gzip
import json
import re
import hashlib
import subprocess
from collections import Counter
from pathlib import Path
from lxml import etree as ET
from freeze_tei_inputs import OUT, BASE, EDITOR, ROOT, HOME, read, sha
from validate_tei_review import pages
from audit_tei_layers import T, ID

V9 = OUT / "candidate-v9"
ED = HOME / "szd-digital-edition"
PID = re.compile(r"o_szd\.\d+")


def digest(b):
    return hashlib.sha256(b).hexdigest()


def witnesses():
    for path in (ROOT / "results").rglob("*"):
        if path.is_file() and path.name.endswith(
            (".json", ".bak", ".tei.xml", "page_001.xml")
        ):
            yield path
    for p in (ROOT / "docs/data").glob("*.json"):
        if p.name != "about.json":
            yield p
    for folder in (
        BASE,
        BASE.parent / "szd",
        EDITOR / "docs/data",
        EDITOR / "evidence",
        EDITOR / "trial-run",
    ):
        for path in folder.rglob("*.xml"):
            if PID.search(path.name):
                yield path
    for p in (EDITOR / "evidence/review").glob("*/*.pruefung.json"):
        yield p
    for path in BASE.parent.glob("readings*.json"):
        yield path
    for suffix in ["*.jsonl", "additional-blind.json", "frozen.json", "review.json"]:
        yield from (BASE.parent / "pilot").glob(suffix)
    yield from (ED / "tei").glob("*.xml")
    yield from (ED / "transcripts").glob("*.md")


def historical(repo, folders):
    cmd = ["git", "-C", str(repo)]
    index = subprocess.check_output(
        cmd + ["rev-list", "--objects", "HEAD", "--", *folders], text=True
    )
    with subprocess.Popen(
        cmd + ["cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as p:
        for line in index.splitlines():
            blob, _, name = line.partition(" ")
            if (
                not (PID.search(name) or name.startswith("docs/data/"))
                or not name.endswith((".tei.xml", ".json", ".bak"))
                or name.endswith(("knowledge.json", "about.json"))
            ):
                continue
            p.stdin.write((blob + "\n").encode())
            p.stdin.flush()
            _, kind, length = p.stdout.readline().split()
            raw = p.stdout.read(int(length))
            if p.stdout.read(1) != b"\n" or kind != b"blob":
                raise ValueError(blob)
            yield repo / name, blob, raw
        p.stdin.close()


def main():
    if (
        sha(V9 / "manifest.json")
        != "7ad832c5bebde9ca25068fa59b80f6813f20dffae7b8a3a5f03688a8d99f7699"
    ):
        raise ValueError("unexpected snapshot")
    census = read(V9 / "page-evidence.json")["objects"]
    rows = read(V9 / "manifest.json")["objects"]
    images = read(V9 / "review.json")["documents"]
    records = {}
    files = []
    prior = {}
    outside = Counter()
    for k, row in rows.items():
        doc = V9 / row["path"]
        if sha(doc) != row["sha256"]:
            raise ValueError(k)
        current = {a["n"]: " ".join(a["words"]) for a in pages(ET.parse(doc).getroot())}
        records[k] = {}
        for n, file in zip(row["sequence"], images[k]["images"], strict=True):
            flags = census[k]["positions"][str(n)]
            records[k][n] = dict(
                **flags,
                image=file,
                image_sha=sha(Path(file)) if file else None,
                flagged=flags["scan"] == "not_inspected_here"
                and flags["tei"] in {"empty", "gap", "partial"},
                current_chars=len(current.get(n, "")),
                witnesses=[],
            )
    print("images checked", flush=True)
    with (ED / "manifest.csv").open(encoding="utf-8-sig") as f:
        ids = {a["folder"]: a["pid"].replace(":", "_") for a in csv.DictReader(f)}

    pilot = {a["id"]: a for a in read(BASE.parent / "pilot/frozen.json")}

    def add(k, n, text, locator, ref="", state=""):
        if n not in records.get(k, {}):
            outside[str(k)] += 1
            return
        target = records[k][n]
        ref = ref or ""
        link = "unbound"
        if target["image"]:
            if ref.endswith("/" + k.replace("_", ":") + f"/IMG.{n}"):
                link = "pid_locator"
            elif ref and Path(ref).name == Path(target["image"]).name:
                link = "filename"
            if ref and not ref.startswith(("http:", "https:", "#")):
                local = (path.parent / ref).resolve()
                if (
                    local.is_relative_to(HOME.parent)
                    and local.is_file()
                    and local.suffix.lower() in (".jpg", ".jpeg")
                ):
                    if (
                        local == Path(target["image"])
                        or sha(local) == target["image_sha"]
                    ):
                        link = "image_match"
                    else:
                        link = "different_image"
        value = " ".join((text or "").split())
        target["witnesses"].append(
            [
                idx,
                locator,
                len(value),
                digest(value.encode()) if value else None,
                ref,
                link,
                state,
            ]
        )

    def ingest(path, raw, blob):
        nonlocal idx
        name = path.relative_to(HOME).as_posix()
        key = name, digest(raw)
        if key in prior:
            files[prior[key]].setdefault("git", []).append(blob)
            return
        idx = len(files)
        prior[key] = idx
        info = dict(path=name, sha=key[1], git=[blob] if blob else [])
        files.append(info)
        match = PID.search(name)
        k = match[0] if match else ids.get(path.stem)
        if path.suffix == ".md":
            folder, pg = path.name.split("_p0", 1)
            n = int(pg.split(".")[0])
            add(
                ids[folder],
                n,
                raw.decode("utf8").split("---", 2)[-1],
                "draft",
                str(ED / "data" / folder / f"{folder}_p{n:03}.jpg"),
            )
            return
        if path.suffix == ".xml":
            root = ET.fromstring(
                raw,
                ET.XMLParser(
                    no_network=True, resolve_entities=False, collect_ids=False
                ),
            )
            if root.tag.endswith("PcGts"):
                page = root.find("{*}Page")
                add(
                    k,
                    1,
                    " ".join(x.text or "" for x in root.iterfind(".//{*}Unicode")),
                    "PAGE",
                    page.get("imageFilename"),
                )
                return
            if root.tag != T + "TEI" or root.find(T + "text/" + T + "body") is None:
                info["skip"] = "no TEI body"
                return
            refs = {
                "#" + x.get(ID): x.find(T + "graphic").get("url")
                for x in root.iter(T + "surface")
                if x.get(ID) and x.find(T + "graphic") is not None
            }
            body = root.find(T + "text/" + T + "body")
            info["annotations"] = sum(
                1 for el in body.iter() if el.get("resp") or el.get("ref")
            )
            for j, x in enumerate(pages(root)):
                add(
                    k,
                    x["n"],
                    " ".join(x["words"]),
                    f"pb[{j}]",
                    refs.get(x["target"], x["target"]),
                    ",".join(str(a) for a in x["gaps"]),
                )
            return
        if path.parent == BASE.parent / "pilot":
            data = (
                [json.loads(b) for b in raw.splitlines() if b]
                if path.suffix == ".jsonl"
                else json.loads(raw)
            )
            for a in data:
                item = pilot.get(a["id"], a)
                oid, n = item["oid"], item["n"]
                if oid not in records:
                    continue
                if records[oid][n]["image_sha"] != (
                    item.get("sha256") or item["image_sha256"]
                ):
                    raise ValueError(a["id"])
                for field in ("working", "baseline", "text"):
                    if isinstance(a.get(field), str):
                        add(
                            oid,
                            n,
                            a[field],
                            a["id"] + "/" + field,
                            records[oid][n]["image"],
                            "pilot",
                        )
            return
        obj = json.loads(raw)
        if path.parent.name == "register" or not isinstance(obj, dict):
            info["skip"] = "register or annotation list"
            return
        if path.name.startswith("readings"):
            for oid, actions in obj.items():
                for j, a in enumerate(actions):
                    add(oid, a["scan"], a.get("after"), f"edit[{j}]", state="fragment")
            return
        if path.name.endswith(".pruefung.json"):
            info["review"] = obj.get("document")
            return
        for offset, a in enumerate(obj.get("objects", [obj])):
            if not isinstance(a, dict):
                continue
            identity = (
                a.get("object_id") or a.get("source", {}).get("id") or a.get("id", "")
            )
            hit = PID.match(str(identity))
            oid = hit[0] if hit else k
            if k and oid != k:
                info["conflict"] = str(identity)
                continue
            refs = (a.get("metadata") or a.get("source") or a).get("images") or []
            data = a.get("result") or a
            if not isinstance(data, dict):
                info["skip"] = "non-object result"
                continue
            if "raw" in data:
                info["raw_chars"] = len(data["raw"] or "")
            if a.get("review"):
                info["review"] = (
                    str(a["review"].get("status"))
                    if isinstance(a["review"], dict)
                    else "present"
                )
            if "judge_result" in a:
                info["judge_fields"] = (
                    list((a["judge_result"] or {}).keys())
                    if isinstance(a["judge_result"], dict)
                    else []
                )
            for j, x in enumerate(data.get("pages") or []):
                if not isinstance(x, dict) or not isinstance(x.get("page"), int):
                    info["nonstandard"] = True
                    continue
                n = x["page"]
                ref = refs[n - 1] if 1 <= n <= len(refs) else x.get("image_filename")
                note = x.get("notes") or ""
                state = (
                    "parser_failure"
                    if "nicht parsebar" in str(note)
                    else x.get("type", "")
                )
                text = x.get("transcription") or x.get("text") or ""
                if isinstance(text, str):
                    if x.get("transcription_llm"):
                        add(
                            oid,
                            n,
                            x["transcription_llm"],
                            f"{offset}/pages/{j}/llm",
                            ref,
                            "alternative",
                        )
                    for z, h in enumerate(x.get("edit_history", [])):
                        if h.get("original_transcription"):
                            add(
                                oid,
                                n,
                                h["original_transcription"],
                                f"{offset}/pages/{j}/edit/{z}",
                                ref,
                                "prior",
                            )
                    add(
                        oid,
                        n,
                        text,
                        f"{offset}/{'result/' if 'result' in a else ''}pages/{j}",
                        ref,
                        state,
                    )
                else:
                    info["nonstandard"] = True

    idx = 0

    def load(p, b, h=None):
        try:
            ingest(p, b, h)
        except (
            ValueError,
            TypeError,
            AttributeError,
            KeyError,
            ET.XMLSyntaxError,
        ) as err:
            files[-1]["error"] = str(err)[:180]

    for path in witnesses():
        load(path, path.read_bytes())
    print("working sources", len(files), flush=True)
    for repo, folders in [
        (ROOT, ["results", "docs/data"]),
        (EDITOR, ["docs/data", "evidence", "trial-run"]),
    ]:
        for path, blob, raw in historical(repo, folders):
            load(path, raw, blob)
    summary = Counter()
    for k, positions in records.items():
        for n, r in positions.items():
            present = any(v[2] and v[6] != "fragment" for v in r["witnesses"])
            status = (
                "missing_image"
                if not r["image"]
                else "no_pb"
                if r["tei"] == "no_pb"
                else "partial"
                if r["tei"] == "partial"
                else "existing"
                if r["current_chars"]
                else "text_candidate"
                if present
                else "observed_nontext"
                if r["scan"]
                in ("blank", "picture", "show_through", "offset_without_message")
                or r["scan"].startswith("colour_view")
                else "parser_failure"
                if any(v[6] == "parser_failure" for v in r["witnesses"])
                else "unresolved"
            )
            r["state"] = status
            summary[status] += 1
    print(
        summary,
        len(files),
        Counter(f.get("error", "")[:45] for f in files).most_common(8),
        flush=True,
    )
    with gzip.open(OUT / "witnesses-v9b.json.gz", "xt", encoding="utf8") as f:
        json.dump(
            dict(
                manifest=sha(V9 / "manifest.json"),
                files=files,
                positions=records,
                outside=outside,
                summary=summary,
            ),
            f,
            ensure_ascii=False,
        )


if __name__ == "__main__":
    main()
