# Pipeline

## prompts/

Prompt-System der VLM-Transkription in Schichten. Ein Objekt-Prompt ersetzt, wo er vorhanden ist, den Gruppen-Prompt.

| Schicht | Datei | Funktion |
|---|---|---|
| 1 — System | `system.md` | Rolle, Regeln, Output-Format (für alle Objekte gleich) |
| 2 — Gruppe | `group_*.md` | Typspezifische Anweisungen pro Dokumentgruppe |
| 2 (Ersatz) — Objekt | `objects/{object_id}.md` | Anweisungen für ein einzelnes Objekt |
| 3 — Kontext | `context_template.md` | Objektspezifische Metadaten aus TEI (zur Laufzeit generiert) |

### Gruppen

| Gruppe | Prompt | Sammlungen | Hauptmerkmal |
|---|---|---|---|
| A | `group_a_handschrift.md` | Lebensdok., Werke | Zweigs Handschrift, Kurrent |
| B | `group_b_typoskript.md` | Lebensdok., Werke, Aufsatz | Maschinenschrift, Durchschläge |
| C | `group_c_formular.md` | Lebensdokumente | Formulare, Urkunden |
| D | `group_d_kurztext.md` | Lebensdokumente | Kurztexte, Karten |
| E | `group_e_tabellarisch.md` | Lebensdok., Aufsatz | Register, Kalender, Listen |
| F | `group_f_korrekturfahne.md` | Werke, Aufsatz | Druck + handschriftl. Korrekturen |
| G | `group_g_konvolut.md` | Werke | Gemischte Materialien |
| H | `group_h_zeitungsausschnitt.md` | Aufsatzablage | Zeitungsdruck, ggf. Fraktur |
| I | `group_i_korrespondenz.md` | Korrespondenzen, Autographen (SZ-AAL) | Briefe, Postkarten |

## Kern-Pipeline

Scripts die den regulaeren Datenfluss bilden (Transkription → Enrichment → Export → Viewer):

| Script | Funktion |
|---|---|
| `config.py` | Pfade, API-Key, Sammlungs-Mapping, Konstanten |
| `tei_context.py` | TEI-Parser: extrahiert Metadaten, generiert Kontext, ordnet Gruppen zu |
| `transcribe.py` | Batch-CLI: Einzel-/Sammlungs-/Gesamtmodus, `--incomplete` fuer unvollstaendige Ergebnisse |
| `result_files.py` | Ergebnisdateien finden, lesen und in einem Schritt ersetzen, Fingerabdruck fuer die Konfliktpruefung |
| `quality_signals.py` | Qualitaetssignale und page.type, Katalog in `knowledge/transcription-verification.md` §2 |
| `verify.py` | Modellkonsensus: Gemini Flash Lite + Flash 3 + Claude Judge |
| `evaluate.py` | CER/WER-Berechnung mit Normalisierung (knowledge/transcription-guidelines.md §5) |
| `build_viewer_data.py` | Baut `catalog.json` + `data/{collection}.json` aus enriched Ergebnis-JSONs |
| `publish.py` | Viewer-Daten und veraltete Exporte in einem Lauf erneuern, vor jedem Commit von Korrekturen |
| `serve.py` | Lokaler Pruefserver: Korrekturen, Freigaben, Rueckfragen |
| `reviewer.py` | Name der pruefenden Person fuer schreibende Zugriffe auf `results/` |

## Export

Ausgabeformate sind Page-JSON v0.2 (internes Arbeitsformat), METS/MODS + PAGE XML (Archiv- und Austauschformat) und TEI für die Edition. Alle Export-Scripts erneuern vorhandene Exporte, die nicht mehr zur Ergebnisdatei passen. Fehlende schreiben sie nur mit `--new`, auch wenn das Objekt genannt ist.

| Script | Funktion |
|---|---|
| `layout_analysis.py` | VLM-basierte Layout-Analyse (Regionen + Bounding Boxes) |
| `export_page_json.py` | OCR + Layout + TEI-Metadaten → Page-JSON v0.2 (Arbeitsformat) |
| `export_pagexml.py` | OCR und Layout → PAGE XML 2019 (Teil des Zielformats) |
| `export_mets.py` | METS-Container mit MODS + optionalen PAGE-XML-Verweisen |
| `export_tei.py` | Page-JSON v0.2 → TEI, deterministisch (`knowledge/teicrafter-integration.md`) |
| `marker_enrich.py` | Optionale Umsetzung der Transkriptionsmarker in TEI-Elemente (`--enrich-markers`) |
| `export_metadata.py` | Belegte objektspezifische Metadaten fuer Page-JSON und TEI |
| `export_base_corpus.py` | Eigenstaendiger Basis-TEI-Stand aus Scan-Inventar und HTR (`knowledge/tei-working-edition.md`) |

## Import

| Script | Funktion |
|---|---|
| `import_autographen.py` | Autographensammlung (SZ-AAL) ins Bild-Backup uebernehmen |
| `import_lebensdokumente_aal.py` | SZ-AAL-Lebensdokumente (L1–L13) in die Sammlung `lebensdokumente` uebernehmen |

## CER und eingefrorene Vergleiche

Verfahren und Reichweite stehen in `knowledge/transcription-verification.md`.

| Script | Funktion |
|---|---|
| `report_cer_from_edits.py` | CER aus Korrekturen, je Korrekturquelle getrennt |
| `report_cer_confirmed.py` | CER der Modellausgabe gegen menschlich bestaetigte Texte |
| `freeze_confirmed_reference.py` | Menschlich bestaetigte Texte als Vergleichsfassung einfrieren |
| `score_frozen_regions.py` | Archivierte und neue Lesungen auf denselben Textregionen vergleichen |

## Diagnose

| Script | Funktion |
|---|---|
| `diagnose_truncation.py` | Vergleicht Seitenzahlen mit den Bildern im Backup, Ausgabe auf stdout oder `--json` |
| `diagnose_coverage.py` | Findet Objekte ohne nutzbaren Text und unterscheidet Fehlschlag und Leervorlage, ohne API-Call |
| `quality_report.py` | Statistiken pro Gruppe und Sammlung |
| `audit_scan_inventory.py` | Vergleicht erwartete Bildpositionen mit dem Backup |
| `backfill_quality_signals.py` | Signale nach einer Regelaenderung neu berechnen; `--new-reason` schreibt nur Objekte, die einen Grund neu erhalten |

## Belege einzelner Ergebnisse

Diese Scripts erzeugten Ergebnisse, auf die sich die Wissensbasis beruft. Fuer den Betrieb des Werkzeugs sind sie nicht noetig.

| Script | Beleg |
|---|---|
| `generate_gt.py` | Drei-Modell-Entwuerfe unter `results/groundtruth/`, braucht API-Zugang |
| `fraktur_postprocess.py` | Woerterbuchvorschlaege fuer Fraktur, Praezision zu gering fuer automatische Korrekturen (`knowledge/evaluation-results.md` §9.1), braucht `pip install pyspellchecker` |
| `edition/` | Isolierte TEI-Arbeitsfassung und Scan-Pruefung. Aufrufe, Reihenfolge und Grenzen in `knowledge/tei-working-edition.md`. Schreibt nicht nach `results/` |

## Tests

`test_*.py` in diesem Ordner sind Regressionstests, `python -m pytest tests/ pipeline/` fuehrt sie zusammen mit `tests/` aus.

## Beispiel

`example_theaterkarte.md` — vollständig zusammengesetzter Prompt (alle 3 Schichten) für o:szd.161.
