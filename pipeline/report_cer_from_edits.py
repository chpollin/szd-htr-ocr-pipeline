"""CER report from corrections, reported separately per correction source.

Approvals without a recorded reviewer are excluded as in report_cer_confirmed.py.
Every eligible edited page contributes Levenshtein edits and normalized reference
characters, using the same normalization as report_cer_confirmed.py.
Pages with an open query are left out. Empty references contribute insertions, and a zero denominator leaves CER
undefined. The reference is the corrected working text (transcription). Who
corrected the page decides what the figure means, so pages are grouped by
the `source` values in their edit_history and never pooled: "human" pages
measure against human corrections, "agent" pages against a vision agent's
corrections, "mixed" pages carry both, "unknown" pages have missing or unrecognised sources.
Human-checked objects WITHOUT edits count as confirmed error-free (CER 0)
under the project convention that approve means collated against the
facsimile; they are reported separately because they were not
character-corrected.

  python pipeline/report_cer_from_edits.py [--collection NAME] [--markdown PATH]
"""

import argparse
import json
from pathlib import Path

from config import RESULTS_BASE
from evaluate import levenshtein, normalize_text
from report_cer_confirmed import (
    HUMAN_STATUSES,
    SKIP_DIRS,
    SKIP_SUFFIXES,
    cer_rate,
)
from result_files import pages_without_open_query
from reviewer import reviewer_recorded

SOURCE_ORDER = ("human", "agent", "mixed", "unknown")
SOURCE_LABELS = {
    "human": "Menschliche Korrekturen",
    "agent": "Agentische Korrekturen",
    "mixed": "Gemischte Korrekturen (Mensch und Agent)",
    "unknown": "Korrekturen mit ungeklärter Quelle",
}


def edit_source(page: dict) -> str:
    """Classify a page by the sources recorded in its edit_history."""
    sources = {h.get("source") for h in page.get("edit_history") or []}
    if sources == {"human"}:
        return "human"
    if sources == {"agent"}:
        return "agent"
    if sources == {"human", "agent"}:
        return "mixed"
    return "unknown"


def collect(
    results_base: Path, collection_filter: str | None
) -> tuple[list[dict], int]:
    rows = []
    approved_without_edits = 0
    for subdir in sorted(results_base.iterdir()):
        if not subdir.is_dir() or subdir.name in SKIP_DIRS:
            continue
        if collection_filter and subdir.name != collection_filter:
            continue
        for f in sorted(subdir.glob("*.json")):
            if f.name.endswith(SKIP_SUFFIXES):
                continue
            data = json.loads(f.read_text(encoding="utf-8"))
            review = data.get("review") or {}
            if not reviewer_recorded(review):
                continue
            pages = pages_without_open_query(data)
            edited = [p for p in pages if "transcription_llm" in p]
            if not edited:
                all_pages = (data.get("result") or {}).get("pages") or []
                if (
                    pages
                    and review.get("status") in HUMAN_STATUSES
                    and not any("transcription_llm" in page for page in all_pages)
                ):
                    approved_without_edits += 1
                continue
            for p in edited:
                raw = normalize_text(p.get("transcription_llm") or "")
                corrected = normalize_text(p.get("transcription") or "")
                distance = levenshtein(raw, corrected)
                chars = len(corrected)
                rows.append(
                    {
                        "object_id": data.get("object_id", f.stem),
                        "collection": data.get("collection", subdir.name),
                        "page": p.get("page"),
                        "source": edit_source(p),
                        "review_status": review.get("status") or "-",
                        "cer": cer_rate(distance, chars),
                        "distance": distance,
                        "chars": chars,
                    }
                )
    return rows, approved_without_edits


def summarize(rows: list[dict]) -> dict[str, dict]:
    """Character-weighted corpus CER per correction source."""
    summary = {}
    for source in SOURCE_ORDER:
        group = [r for r in rows if r["source"] == source]
        if not group:
            continue
        chars = sum(r["chars"] for r in group)
        distance = sum(r["distance"] for r in group)
        summary[source] = {
            "pages": len(group),
            "objects": len({r["object_id"] for r in group}),
            "chars": chars,
            "distance": distance,
            "cer": cer_rate(distance, chars),
        }
    return summary


def render(rows: list[dict], approved_clean: int) -> str:
    summary = summarize(rows)
    lines = [
        "# CER aus Korrekturen, getrennt nach Korrekturquelle",
        "",
        (
            "Beide Texte werden pro Seite mit `evaluate.normalize_text` normalisiert. "
            "Die CER teilt die Summe der Levenshtein-Distanzen durch die Summe der "
            "Referenzzeichen. Auch bei leerer Referenz zählen Einfügungen. "
            "Die Gruppen folgen `edit_history.source` und umfassen unterschiedliche Seiten. "
            "Die CER umfasst nur bearbeitete Seiten. Seiten mit offener Rückfrage und "
            "Objekte mit Freigabe ohne belegte Prüfperson bleiben ausgeschlossen."
        ),
        "",
    ]
    for source, s in summary.items():
        rate = s["cer"]
        rate_text = f"{rate:.3%}" if rate is not None else "undefiniert"
        lines.append(
            f"- {SOURCE_LABELS[source]}: {s['pages']} Seiten ({s['objects']} Objekte, "
            f"{s['chars']:,} Zeichen Referenz, {s['distance']:,} Edits), Korpus-CER **{rate_text}**"
        )
    lines += [
        f"- Menschlich geprüfte Objekte ohne gespeicherte Änderungen außerhalb dieser Auswertung: {approved_clean} Objekte",
        "",
        "| Objekt | Sammlung | Seite | Quelle | Review-Status | CER | Zeichen | Edits |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in sorted(
        rows, key=lambda r: (SOURCE_ORDER.index(r["source"]), -(r["cer"] or 0))
    ):
        rate = r["cer"]
        rate_text = f"{rate:.2%}" if rate is not None else "undefiniert"
        lines.append(
            f"| {r['object_id']} | {r['collection']} | {r['page']} | {r['source']} | "
            f"{r['review_status']} | {rate_text} | {r['chars']} | {r['distance']} |"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--collection")
    parser.add_argument("--markdown", help="optional output path for a markdown report")
    args = parser.parse_args()

    rows, approved_clean = collect(RESULTS_BASE, args.collection)
    if not rows:
        print("Keine editierten Seiten mit transcription_llm gefunden.")
        print(f"(Mensch-geprueft ohne Edits: {approved_clean} Objekte)")
        return

    report = render(rows, approved_clean)
    print(report)
    if args.markdown:
        Path(args.markdown).write_text(report + "\n", encoding="utf-8")
        print(f"\nReport: {args.markdown}")


if __name__ == "__main__":
    main()
