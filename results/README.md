# results/ — Ergebnis-Dateien der HTR-Pipeline

Jede Sammlung hat einen Unterordner. Pro Objekt koennen mehrere Dateien existieren:

## Dateitypen

| Muster | Beispiel | Beschreibung |
|---|---|---|
| `{id}_{model}.json` | `o_szd.100_gemini-3.1-flash-lite-preview.json` | **Primaere Transkription** — Hauptergebnis der Pipeline. Enthaelt `result.pages[]`, `quality_signals`, optional `review`. |
| `{id}_consensus.json` | `o_szd.100_consensus.json` | **Modellkonsensus** — Vergleich von 2-3 Modellen (Flash Lite + Flash/Pro + Claude Judge). Erzeugt von `verify.py`. |
| `{id}_gemini-3.1-pro.json` | `o_szd.100_gemini-3.1-pro.json` | **Zweittranskription** — Gemini Pro als Vergleichsmodell fuer Konsensus. |
| `{id}_layout.json` | `o_szd.100_layout.json` | **Layout-Analyse** — VLM-basierte Regionenerkennung (Bounding Boxes). Erzeugt von `layout_analysis.py`. |
| `{id}_page.json` | `o_szd.100_page.json` | **Page-JSON v0.2** (Arbeitsformat) — OCR + Layout + deskriptive Metadaten (Dublin Core/MODS). Erzeugt von `export_page_json.py`. |
| `{id}_page/` | `o_szd.100_page/page_001.xml` | **PAGE XML 2019** (Teil des Zielformats) — eine Datei pro Seite. Erzeugt von `export_pagexml.py`. |
| `{id}_gt_draft.json` | (nur in `groundtruth/`) | **GT-Draft** — 3-Modell-Konsensus als Grundlage fuer manuelles Ground-Truth-Review. |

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

Die Primärdatei enthält den Modelltext und gegebenenfalls spätere Bearbeitungen. `build_viewer_data.py` liest zusätzlich verfügbare Konsensdaten, Layouts und GT-Entwürfe. Der Prüfstatus eines Exports kann vom aktuellen Stand der Primärdatei abweichen.
