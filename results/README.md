# results/ — Ergebnis-Dateien der HTR-Pipeline

Jede Sammlung hat einen Unterordner. Pro Objekt koennen mehrere Dateien existieren:

## Dateitypen

| Muster | Beispiel | Beschreibung |
|---|---|---|
| `{id}_{model}.json` | `o_szd.100_gemini-3.1-flash-lite-preview.json` | **Primaere Transkription** — Hauptergebnis der Pipeline. Enthaelt `result.pages[]`, `quality_signals`, optional `review` (Pruefstatus) und `consult` (Rueckfragen). |
| `{id}_consensus.json` | `o_szd.100_consensus.json` | **Modellkonsensus** — Vergleich von Flash Lite und Flash, beurteilt von Claude. Erzeugt von `verify.py`. |
| `{id}_gemini-3.1-pro.json` | `o_szd.100_gemini-3.1-pro.json` | **Zweittranskription** — Gemini Pro als drittes Modell der GT-Entwuerfe. |
| `{id}_layout.json` | `o_szd.100_layout.json` | **Layout-Analyse** — VLM-basierte Regionenerkennung (Bounding Boxes). Erzeugt von `layout_analysis.py`. |
| `{id}_page.json` | `o_szd.100_page.json` | **Page-JSON v0.2** (Arbeitsformat) — OCR + Layout + deskriptive Metadaten (Dublin Core/MODS). Erzeugt von `export_page_json.py`. |
| `{id}_page/` | `o_szd.100_page/page_001.xml` | **PAGE XML 2019** (Teil des Zielformats) — eine Datei pro Seite. Erzeugt von `export_pagexml.py`. |
| `{id}_mets.xml` | `o_szd.100_mets.xml` | **METS/MODS** — Archivcontainer mit Metadaten, Bild- und PAGE-XML-Verweisen. Erzeugt von `export_mets.py`. |
| `{id}.tei.xml` | `o_szd.1079.tei.xml` | **TEI** fuer teiCrafter, nur fuer einzelne Objekte. Erzeugt von `export_tei.py` aus dem Page-JSON. |
| `{id}.enriched.tei.xml` | `o_szd.2215.enriched.tei.xml` | **TEI mit ausgezeichneten Markern**. Erzeugt mit `export_tei.py --enrich-markers`. |
| `{id}_gt_draft.json` | (nur in `groundtruth/`) | **GT-Draft** — 3-Modell-Konsensus als Beleg der GT-Pipeline. Kein menschlich geprueftes Ergebnis. |

## Ordnerstruktur

```
results/
├── lebensdokumente/
├── werke/
├── aufsatzablage/
├── korrespondenzen/
├── autographen/
└── groundtruth/
```

Der frühere Verzeichnisstand in `4e7d4e8:results/README.md` nennt 127 Lebensdokumente, 54 Werke, 115 Aufsätze, 1.032 Korrespondenzobjekte und 18 GT-Entwürfe. Diese Aufstellung erfasst die zusätzliche Ablage `autographen/` nicht.

Objektzahlen mit `python pipeline/transcribe.py --all --dry-run` pruefen.

## Primaeres Ergebnis vs. Nebenprodukte

Die Primärdatei enthält den Modelltext und gegebenenfalls spätere Bearbeitungen. `build_viewer_data.py` liest zusätzlich verfügbare Konsensdaten und Layouts. Exporte werden bei einer Korrektur nicht mitgeschrieben. `python pipeline/publish.py` erneuert alle, die von der Primärdatei abweichen.
