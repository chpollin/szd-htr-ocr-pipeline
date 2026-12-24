# Pipeline

## prompts/

Prompt-System der VLM-Transkription in Schichten. Ein Objekt-Prompt ersetzt, wo er vorhanden ist, den Gruppen-Prompt.

| Schicht | Datei | Funktion |
|---|---|---|
| 1 — System | `system.md` | Rolle, Regeln, Output-Format (für alle Objekte gleich) |
| 2 — Gruppe | `group_*.md` | Typspezifische Anweisungen pro Dokumentgruppe |
| 2 (Ersatz) — Objekt | `objects/{object_id}.md` | Anweisungen für ein einzelnes Objekt |
| 3 — Kontext | `context_template.md` | Objektspezifische Metadaten aus TEI (zur Laufzeit generiert) |

### Gruppen (9 Stueck)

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
| `transcribe.py` | Batch-CLI: Einzel-/Sammlungs-/Gesamtmodus mit Rate-Limit-Retry |
| `quality_signals.py` | Qualitaetssignale und page.type, Katalog in `knowledge/transcription-verification.md` §2 |
| `verify.py` | Modellkonsensus: Gemini Flash Lite + Flash 3 + Claude Judge |
| `evaluate.py` | CER/WER-Berechnung mit Normalisierung (knowledge/transcription-guidelines.md §5) |
| `build_viewer_data.py` | Baut `catalog.json` + `data/{collection}.json` aus enriched Ergebnis-JSONs |
| `serve.py` | Lokaler Dev-Server mit Review-API (Approve/Edit) |
| `reviewer.py` | Name der pruefenden Person fuer schreibende Zugriffe auf `results/` |
| `import_reviews.py` | Expert-Review Write-Back (Frontend-Export → Pipeline-JSON) |

## Export

Ausgabeformate sind Page-JSON v0.2 (internes Arbeitsformat), METS/MODS + PAGE XML (Archiv- und Austauschformat) und TEI für die Edition.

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

## TEI-Arbeitsfassung und Scan-Pruefung

Diese Scripts bauen und pruefen die isolierte TEI-Arbeitsfassung. Aufrufe, Reihenfolge und Grenzen stehen in `knowledge/tei-working-edition.md`. Sie schreiben nicht in die Transkriptionen unter `results/`.

- Scan-Inventar und Bilder: `audit_scan_inventory.py`, `check_review_images.py`, `check_review_overlap.py`, `triage_unread_scans.py`
- Eingaben und Kandidaten: `freeze_tei_inputs.py`, `tei_ingest_sources.py`, `build_tei_review.py`, `refine_tei_review.py`, `continue_tei_review.py`, `apply_scan_readings.py`, `rebind_witnesses.py`
- Textzeugen: `tei_scan_witnesses.py`, `reconcile_witnesses.py`, `compare_witnesses.py`, `compare_edition_snapshots.py`
- Pruefung: `validate_tei_review.py`, `audit_tei_layers.py`, `tei_embedded_rules.py`, `check_review_authorities.py`, `check_sent_controls.py`
- Pruefauftraege und Berichte: `tei_review_report.py`, `review_open_positions.py`, `review_page_evidence.py`, `review_scan_sequence.py`

## Diagnose & Werkzeuge

Einmal- oder Gelegenheits-Scripts fuer Analyse, Reparatur und Batch-Steuerung:

| Script | Funktion | Status |
|---|---|---|
| `diagnose_truncation.py` | Vergleicht Seitenzahlen in JSONs mit Backup-Bildern, findet Truncation | Aktiv — Output auf stdout oder `--json` |
| `diagnose_coverage.py` | Findet Objekte ohne nutzbaren Text und unterscheidet Fehlschlag und Leervorlage, ohne API-Call | Aktiv |
| `fraktur_postprocess.py` | Woerterbuch-basierte Fraktur-Korrektur (f↔s etc.), nur Vorschlaege | Prototyp — 38% Precision, brauchbar als Flagging-Tool |
| `quality_report.py` | Aggregierte Statistiken pro Gruppe/Sammlung (CLI + JSON) | Aktiv |
| `run_sample_batch.py` | Gezielter Batch: fuellt jede Gruppe auf 10 auf | Erledigt (Sample komplett) |
| `generate_gt.py` | 3-Modell-GT-Pipeline (Flash Lite + Flash + Pro) | Aktiv — Entwuerfe unter `results/groundtruth/` |
| `backfill_page_types.py` | Stempelt page.type auf bestehende JSONs | Einmal-Migration, erledigt |
| `backfill_quality_signals.py` | Recompute quality_signals nach Schwellenwert-Aenderungen (`--incomplete-only`: nur partial/failed) | Bei Bedarf |
| `salvage_raw_results.py` | Vollstaendige Seiten aus abgebrochenen Modellantworten (`result.raw`) uebernehmen, ohne API-Call | Einmal-Migration, erledigt 2026-09-25 |
| `backfill_transcription_llm.py` | Setzt `transcription_llm` auf schon bearbeiteten Seiten | Einmal-Migration, erledigt |
| `backfill_edit_history.py` | Retroaktives edit_history-Patching aus Git-History | Einmal-Migration, erledigt |

## Tests

`test_*.py` in diesem Ordner sind Regressionstests, `python -m pytest tests/ pipeline/` fuehrt sie zusammen mit `tests/` aus.

## Beispiel

`example_theaterkarte.md` — vollständig zusammengesetzter Prompt (alle 3 Schichten) für o:szd.161.
