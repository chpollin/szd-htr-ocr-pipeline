"""Build catalog.json + data/{collection}.json from enriched result files."""

import json
import re
from difflib import SequenceMatcher

from config import (
    COLLECTION_LABELS, COLLECTIONS, DATA_DIR as TEI_DIR, DUPLICATES, GROUP_LABELS,
    INGEST_INFO, PROJECT_ROOT, RESULTS_BASE, UNIT_TERMS,
)
from result_files import list_result_files, open_queries, write_json
from reviewer import reviewer_recorded
from tei_context import list_tei_objects

DOCS_DIR = PROJECT_ROOT / "docs"
CATALOG_PATH = DOCS_DIR / "catalog.json"
DATA_DIR = DOCS_DIR / "data"
GAMS_BASE = "https://gams.uni-graz.at/"


def load_consensus(result_file) -> dict | None:
    """Load Modellkonsensus data for an object if it exists."""
    consensus_file = result_file.parent / (
        result_file.stem.split("_gemini")[0].split("_claude")[0] + "_consensus.json"
    )
    if not consensus_file.exists():
        return None
    try:
        data = json.loads(consensus_file.read_text(encoding="utf-8"))
        cons = data.get("consensus", {})
        judge_pages = data.get("judge_data", {}).get("pages", [])
        # Merge transcription texts from judge_data into consensus pages
        pages = []
        for cp in cons.get("pages", []):
            page_entry = {
                "page": cp.get("page", 0),
                "cer": cp.get("cer"),
                "cer_orderless": cp.get("cer_orderless"),
                "agreement": cp.get("agreement", ""),
                "type": cp.get("type", "content"),
            }
            # Find matching judge page for transcription texts
            jp = next((j for j in judge_pages if j.get("page") == cp.get("page")), None)
            if jp:
                page_entry["transcription_a"] = jp.get("transcription_a", "")
                page_entry["transcription_b"] = jp.get("transcription_b", "")
            pages.append(page_entry)
        return {
            "category": cons.get("category", ""),
            "effective_cer": cons.get("effective_cer", 0),
            "overall_cer": cons.get("overall_cer", 0),
            "word_overlap": cons.get("word_overlap", 0),
            "content_pages": cons.get("content_pages", 0),
            "skipped_pages": cons.get("skipped_pages", 0),
            "model_a": data.get("model_a", ""),
            "model_b": data.get("model_b", ""),
            "pages": pages,
        }
    except (json.JSONDecodeError, KeyError):
        return None


def extract_signature(title: str) -> tuple[str, str]:
    """Extract signature from title. Returns (title_clean, signature)."""
    parts = title.rsplit(",", 1)
    if len(parts) == 2 and parts[1].strip().startswith("SZ-"):
        return parts[0].strip(), parts[1].strip()
    return title, ""


def derive_unit(signature: str) -> str:
    """Archival unit = signature minus its last dot segment.

    SZ-AAL/B1.113 -> SZ-AAL/B1; signatures without a dot segment
    (SZ-AAP/L3) are their own unit.
    """
    if not signature:
        return ""
    return re.sub(r"\.[^./]+$", "", signature)


def compute_verification(pages: list[dict]) -> dict:
    """Compute verification metrics from transcription text."""
    uncertain = 0
    illegible = 0
    total_chars = 0
    empty_pages = 0

    for page in pages:
        text = page.get("transcription", "")
        if not text.strip():
            empty_pages += 1
            continue
        total_chars += len(text)
        uncertain += len(re.findall(r"\[\?\]", text))
        illegible += len(re.findall(r"\[\.\.\..*?\]", text))

    non_empty = len(pages) - empty_pages
    return {
        "uncertainCount": uncertain,
        "illegibleCount": illegible,
        "totalChars": total_chars,
        "emptyPages": empty_pages,
        "avgCharsPerPage": round(total_chars / non_empty) if non_empty else 0,
    }


SHOW_THROUGH = re.compile(
    r"durchschein|bleed|spiegel(?:verkehrt|bild)|durch das Papier|Durchschlag von Seite", re.I)


def show_through_pages(pages: list[dict]) -> list[int]:
    """1-based pages whose text was probably read from ink showing through the paper.

    The model's own note has to mention it and the text has to stand on another
    page of the object too. The note alone also names letters with faint ink or
    text that was rightly left out. Pages without such a note are not found.
    """
    texts = [re.sub(r"\W+", "", p.get("transcription") or "").lower() for p in pages]

    def repeated(text: str, other: str) -> bool:
        if text in other:
            return True
        blocks = SequenceMatcher(None, text, other, autojunk=False).get_matching_blocks()
        return sum(b.size for b in blocks if b.size >= 4) >= 0.9 * len(text)

    return [
        i + 1 for i, page in enumerate(pages)
        if texts[i] and SHOW_THROUGH.search(page.get("notes") or "")
        and any(j != i and other and repeated(texts[i], other) for j, other in enumerate(texts))
    ]


# Labels the model invented for its own descriptions. The first word decides, because
# brackets such as [1927.] or [Nachdruck verboten.] stand on the sheet. The forms of
# transcription-guidelines.md §3.1 are left out. Also run by the viewer, so the
# expression has to mean the same in JavaScript.
DESCRIPTIVE_BRACKET = (
    r"\[(?!(?:Abbildung|Unterschrift)\]|(?:Stempel|Poststempel|Marginalie):)"
    r"(?:Randnotiz|Randtext|Rand |(?:am|seitlich)[^\]\n]* rand|vertikal|umgedreht|quer geschrieben|"
    r"Unterschrift|Signatur|Bild|Abbildung|Logo|Grafik|Vignette|Werb|Anzeige:|Briefmarke|Aufkleber|"
    r"Stempel|Poststempel|eingef(?:ü|ue)gt|durchgestrichen|handschriftlich|gedruckt|bleistift|"
    r"unleserlich|abgeschnitten|Farbkarte|Farbskala|Grauskala|Adressseite|Adressfeld|Absender:|"
    r"Empf(?:ä|ae)nger:|Leere?(?: Seite)?(?=\])|Spalte|Text bricht|Tabelle|IMG_)[^\]\n]*\]"
)


def bracket_pages(pages: list[dict]) -> list[int]:
    """1-based pages whose text holds a description by the model in square brackets."""
    find = re.compile(DESCRIPTIVE_BRACKET, re.I)
    return [i for i, page in enumerate(pages, 1) if find.search(page.get("transcription") or "")]


def build():
    objects = []

    # Scan collection result directories (skip groundtruth/)
    SKIP_DIRS = {"groundtruth"}
    result_files = []
    for subdir in sorted(RESULTS_BASE.iterdir()):
        if subdir.is_dir() and subdir.name not in SKIP_DIRS:
            result_files.extend(list_result_files(subdir))

    tei_objects = {
        name: list_tei_objects(TEI_DIR / info["tei"])
        for name, info in COLLECTIONS.items() if (TEI_DIR / info["tei"]).exists()
    }
    for result_file in result_files:

        data = json.loads(result_file.read_text(encoding="utf-8"))

        # Skip non-enriched legacy results (no "collection" key)
        if "collection" not in data:
            continue

        group_key = data.get("group", "")
        group_letter, group_label = GROUP_LABELS.get(group_key, ("?", group_key))

        meta = data.get("metadata", {})
        result = data.get("result", {})
        pid = data["object_id"].replace("o_szd.", "o:szd.")

        # Determine which GAMS images to use per page
        all_images = meta.get("images", [])

        # Ingest-/Provenienz-Metadaten (leer fuer regulaere GAMS-Objekte)
        prov = meta.get("provenance") or {}
        ingest_label = prov.get("ingest_label", "")
        pid_status = prov.get("pid_status", "")
        is_placeholder = bool(prov) and not prov.get("in_gams", False)
        if is_placeholder:
            # Faksimiles noch nicht im GAMS -> lokale Dev-Server-Route aus BACKUP_ROOT.
            # Auf anderen Rechnern/GitHub Pages laeuft die Route ins Leere (onerror-Fallback);
            # sobald das Objekt im GAMS ist (in_gams=true), greift wieder die GAMS-URL unten.
            all_images = [
                f"/local-image/{data['collection']}/{data['object_id']}/IMG_{i + 1}.jpg"
                for i in range(len(all_images))
            ]

        raw_pages = result.get("pages", [])
        has_real_pages = bool(raw_pages)
        if not raw_pages and all_images:
            # Totalausfall (leere/kaputte Modellantwort): Pages entstehen sonst nur
            # aus transkribierten Seiten, das Objekt stuende ohne Faksimile im Viewer.
            # Platzhalter mit dem Prefix aus quality_signals.UNTRANSCRIBED_PREFIXES,
            # damit app.js die Scans als "Nicht transkribiert" (nicht leer) zeigt.
            raw_pages = [
                {"page": i + 1, "transcription": "",
                 "notes": "Nicht transkribiert: Modellantwort ohne verwertbare Seiten."}
                for i in range(len(all_images))
            ]
        # Filter out color_chart pages (archival reference only, no transcription).
        # Attach 1-based page_position (index in result.pages, knowledge/data.md §9)
        # so edits address the exact slot even on duplicate page numbers or color_chart shifts.
        filtered = [(i, p) for i, p in enumerate(raw_pages) if p.get("type") != "color_chart"]
        if has_real_pages:
            pages = [{**p, "page_position": i + 1} for i, p in filtered]
        else:
            pages = [dict(p) for _, p in filtered]
        page_images = [all_images[i] for i, _ in filtered if i < len(all_images)] if all_images else []

        full_title = meta.get("title", "")
        title_clean, signature = extract_signature(full_title)

        # Get classification + objecttyp from TEI
        collection = data["collection"]
        tei_meta = tei_objects[collection].get(pid, {})
        classification = tei_meta.get("classification", "")
        objecttyp = tei_meta.get("objecttyp", "")
        # Fallback for Korrespondenzen (no TEI classification) — parse title
        if not objecttyp and collection == "korrespondenzen":
            tl = full_title.lower()
            if "ansichtspostkarte" in tl:
                objecttyp = "Ansichtspostkarte"
            elif "postkarte" in tl:
                objecttyp = "Postkarte"
            elif "telegramm" in tl:
                objecttyp = "Telegramm"
            else:
                objecttyp = "Brief"
        if not classification and collection == "korrespondenzen":
            classification = "Korrespondenz"

        verification = compute_verification(pages)
        verification["vlmConfidence"] = result.get("confidence", "")

        # quality_signals from enriched JSON (added by transcribe.py or backfill)
        qs = data.get("quality_signals", {})

        # Expert review status (set through serve.py)
        review = data.get("review")

        # Modellkonsensus data (from verify.py)
        consensus = load_consensus(result_file)

        # Layout regions (from layout_analysis.py)
        layout_path = result_file.parent / f"{data['object_id']}_layout.json"
        layout_by_page = {}
        has_layout = False
        if layout_path.exists():
            try:
                layout_data = json.loads(layout_path.read_text(encoding="utf-8"))
                for lp in layout_data.get("pages", []):
                    layout_by_page[lp["page"]] = lp.get("regions", [])
                has_layout = bool(layout_by_page)
            except (json.JSONDecodeError, KeyError):
                pass

        # Merge layout regions into pages
        if has_layout:
            for p in pages:
                page_num = p.get("page", 0)
                if page_num in layout_by_page:
                    p["layout_regions"] = layout_by_page[page_num]

        obj = {
            "id": result_file.stem,
            "collection": data["collection"],
            "label": title_clean[:40],
            "group": group_letter,
            "groupLabel": group_label,
            "pid": pid,
            "title": full_title,
            "titleClean": title_clean,
            "signature": signature,
            "classification": classification,
            "objecttyp": objecttyp,
            "lang": meta.get("language", ""),
            "model": data.get("model", ""),
            "thumbnail": (all_images[0] if is_placeholder and all_images
                          else GAMS_BASE + pid + "/THUMBNAIL"),
            "images": page_images,
            "ingestLabel": ingest_label,
            "pidStatus": pid_status,
            "pages": pages,
            "hasTranscribedPages": has_real_pages,
            "confidence": result.get("confidence", ""),
            "confidenceNotes": result.get("confidence_notes", ""),
            "pageCount": len(pages),
            "verification": verification,
            "needsReview": qs.get("needs_review", False),
            "needsReviewReasons": qs.get("needs_review_reasons", []),
            "blankPages": qs.get("blank_pages", 0),
            "contentPages": qs.get("content_pages", 0),
            "quality_signals": {
                "total_chars": qs.get("total_chars", 0),
                "total_words": qs.get("total_words", 0),
                "total_pages": qs.get("total_pages", 0),
                "empty_pages": qs.get("empty_pages", 0),
                "blank_pages": qs.get("blank_pages", 0),
                "content_pages": qs.get("content_pages", 0),
                "color_chart_pages": qs.get("color_chart_pages", 0),
                "chars_per_page": qs.get("chars_per_page", []),
                "chars_per_page_median": qs.get("chars_per_page_median", 0),
                "marker_uncertain_count": qs.get("marker_uncertain_count", 0),
                "marker_illegible_count": qs.get("marker_illegible_count", 0),
                "marker_density": qs.get("marker_density", 0),
                "dwr_score": qs.get("dwr_score", 0),
                "duplicate_page_pairs": qs.get("duplicate_page_pairs", []),
                "language_expected": qs.get("language_expected", ""),
                "language_detected": qs.get("language_detected", ""),
                "language_match": qs.get("language_match", True),
                "page_length_anomalies": qs.get("page_length_anomalies", []),
                "needs_review": qs.get("needs_review", False),
                "needs_review_reasons": qs.get("needs_review_reasons", []),
            },
            "consensus": consensus,  # None if no consensus file exists
            # Hidden colour charts can hold text, mostly of a second shot of a page.
            "hiddenTextPages": [
                i + 1 for i, p in enumerate(raw_pages)
                if p.get("type") == "color_chart" and (p.get("transcription") or "").strip()
            ],
            "review": review,  # None if not yet reviewed
            "consult": data.get("consult") or [],
            "openConsult": open_queries(data),
            "hasLayout": has_layout,
        }
        objects.append(obj)

    if not objects:
        raise SystemExit(f"Keine Ergebnisse unter {RESULTS_BASE}. Die vorhandenen Viewer-Daten bleiben.")

    # Sort: by collection, then by group
    objects.sort(key=lambda o: (o["collection"], o["group"]))

    collections = sorted(set(o["collection"] for o in objects))

    # --- catalog.json: lightweight metadata only ---
    catalog_objects = []
    for obj in objects:
        catalog_objects.append({
            "id": obj["id"],
            "collection": obj["collection"],
            "label": obj["label"],
            "group": obj["group"],
            "groupLabel": obj["groupLabel"],
            "pid": obj["pid"],
            "title": obj["title"],
            "titleClean": obj["titleClean"],
            "signature": obj["signature"],
            "unit": derive_unit(obj["signature"]),
            "classification": obj["classification"],
            "objecttyp": obj["objecttyp"],
            "lang": obj["lang"],
            "model": obj["model"],
            "ingestLabel": obj["ingestLabel"],
            "pidStatus": obj["pidStatus"],
            "confidence": obj["confidence"],
            "pageCount": obj["pageCount"],
            "thumbnail": obj["thumbnail"],
            "verification": obj["verification"],
            "needsReview": obj["needsReview"],
            "needsReviewReasons": obj["needsReviewReasons"],
            "blankPages": obj.get("blankPages", 0),
            "contentPages": obj.get("contentPages", 0),
            "dwrScore": obj.get("quality_signals", {}).get("dwr_score", 0),
            "consensusCategory": obj["consensus"]["category"] if obj.get("consensus") else None,
            "consensusCer": obj["consensus"]["effective_cer"] if obj.get("consensus") else None,
            "reviewStatus": obj["review"].get("status") if obj.get("review") else None,
            "hasLayout": obj.get("hasLayout", False),
        })
        if not reviewer_recorded(obj.get("review")):
            catalog_objects[-1]["reviewerRecorded"] = False
        review = obj.get("review") or {}
        if review.get("corrected_at"):
            catalog_objects[-1]["correctedSinceApproval"] = True
            catalog_objects[-1]["groundTruthLapsed"] = review.get("previous_status") == "gt_verified"
        if obj["openConsult"]:
            catalog_objects[-1]["openConsult"] = obj["openConsult"]
        if original := DUPLICATES.get(obj["pid"].replace(":", "_")):
            catalog_objects[-1]["duplicateOf"] = original.replace("_", ":")
        if show_through := show_through_pages(obj["pages"]):
            catalog_objects[-1]["showThroughPages"] = show_through
        if brackets := bracket_pages(obj["pages"]):
            catalog_objects[-1]["bracketPages"] = brackets

    catalog = {
        "objects": catalog_objects,
        "collections": collections,
        "meta": {
            # source of truth is config.py; the frontend only reads
            "unitTerms": UNIT_TERMS,
            "ingestInfo": INGEST_INFO,
            "collectionLabels": COLLECTION_LABELS,
            "descriptiveBracket": DESCRIPTIVE_BRACKET,
        },
    }
    write_json(CATALOG_PATH, catalog)
    print(f"Katalog: {CATALOG_PATH} ({len(catalog_objects)} Objekte)")

    # --- data/{collection}.json: full objects with transcription text ---
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for col in collections:
        col_objects = []
        for obj in objects:
            if obj["collection"] != col:
                continue
            col_objects.append({
                "id": obj["id"],
                "images": obj["images"],
                "pages": obj["pages"],
                "hasTranscribedPages": obj["hasTranscribedPages"],
                "confidence": obj["confidence"],
                "confidenceNotes": obj["confidenceNotes"],
                "verification": obj["verification"],
                "quality_signals": obj.get("quality_signals", {}),
                "consensus": obj.get("consensus"),
                "review": obj.get("review"),
                **{k: obj[k] for k in ("consult", "hiddenTextPages") if obj[k]},
            })
        col_path = DATA_DIR / f"{col}.json"
        write_json(col_path, {"objects": col_objects})
        print(f"  {col}: {col_path} ({len(col_objects)} Objekte)")

    print(f"Gesamt: {len(objects)} Objekte, {len(collections)} Sammlungen")


if __name__ == "__main__":
    build()
