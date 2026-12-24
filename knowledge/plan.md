---
title: "Plan"
aliases: [verification-fair4rs, "Implementierungsplan", "Roadmap", "Phasenplan"]
project:
  name: "SZD OCR/HTR Pipeline"
  repository: "https://github.com/chpollin/szd-htr-ocr-pipeline"
method:
  name: "Promptotyping"
  url: "https://dhcraft.org/Promptotyping/"
template:
  name: "Vorlage Plan"
  version: 0.3
  url: "https://dhcraft.org/Promptotyping/promptotyping-document/plan"
  alias: "https://dhcraft.org/Promptotyping/#promptotyping-document-plan"
status: active
created: 2026-03-30
updated: 2026-12-23
language: de
authors: [Christopher Pollin]
type: plan
related:
  - "[[specification]]"
  - "[[journal]]"
  - "[[INDEX]]"
---
# Plan

Der Plan führt die angenommene Zukunftsarbeit der Pipeline in Phasen, vom laufenden Qualitätsausbau bis zur Übergabe an die DIA-XAI-Bewertung. Er führt nur offene Aufgaben. Gefallene Entscheidungen wandern in [[specification]], Abgeschlossenes steht im [[journal]] und bis zum 2026-12-17 als erledigte Liste in der Git-Historie dieses Dokuments (`660d496`).

## Zielbild

- Jedes Objekt des Bestands hat eine vollständige Transkription oder ist als unvollständig gekennzeichnet und für einen Neulauf vorgemerkt.
- Die Qualitätssignale sind gegen menschlich geprüfte Texte kalibriert, und die Editionsregeln decken die beim Review aufgetretenen Fälle ab.
- Page-JSON, PAGE XML und METS/MODS liegen für den gesamten transkribierten Bestand vor, und ein GAMS-Reingest ist erprobt.
- Die Ergebnisse stehen als Eingabe für den Expert-in-the-Loop-Workflow von DIA-XAI bereit.

## Phasen und Milestones

| Phase | Inhalt | Stand |
|---|---|---|
| Phase 1–3 | Grundlagen, alle Sammlungen, Pipeline-Automatisierung | abgeschlossen, Verlauf in [[journal]] |
| Phase 4 | Qualität und Vergleich | laufend |
| Phase 5 | Export und Austauschformate | Arbeitsformat und Zielformat implementiert, Reingest und teiCrafter offen |
| Phase 6 | DIA-XAI-Bewertung | ab Oktober 2026 |
| FAIR4RS | Findability des Repositorys | teilweise umgesetzt |

### Phase 4: Qualitaet & Vergleich (laufend)

#### 4a: Ground Truth
- [~] **Expert-Review**: Die frühere Meldung zu 153, 137 und 194 ist in den vorliegenden GT-Entwürfen nicht belegt. Entwurfsstatus und Prüfvermerke der Primärdateien getrennt abgleichen. Siehe [[journal]] vom 12. Dezember 2026.
- [ ] **Editionsrichtlinien pflegen** — das Richtlinien-Panel im Viewer zeigt §3 des
      Annotationsprotokolls. Faelle, die beim Redigieren auftauchen und dort nicht geregelt sind,
      gehoeren zurueck in `knowledge/transcription-guidelines.md` und von dort ins Panel. Offen ist,
      ob das Panel Gruppen-spezifische Regeln (§4: Umschlaege, Stempel, Formularfelder, mehrere
      Haende) ebenfalls aufnehmen sollte — bisher nur die gruppenunabhaengigen Marker.
- [ ] **Regel fuer Abbildungen und undefinierte Klammern** (Operator-Feedback 2026-10-02) —
      das Modell beschreibt Abbildungen in selbst erfundenen Klammern (`[Abbildung: …]`,
      `[Bild: …]`, `[Bildunterschrift: …]`; 68 in 17 Objekten, v. a. Aufsatzablage), teils mit der
      echten Bildunterschrift in der Klammer. Gleiches Muster bei `[Unterschrift]` (169 in 112
      Objekten), `[eingefuegt]`, `[Randnotiz links:]`. Erst editorisch entscheiden
      (Annotationsprotokoll §8 Nr. 5), dann System-Prompt, `evaluate.py`-Normalisierung und
      `marker_enrich.py` (→ `<figure>`/`<figDesc>`) nachziehen. Befund →
      `reports/issue-review-fehlersammlung.md`, Befund 2 (Issue #1)
- [ ] **Regel fuer Text am Bildrand von Detailaufnahmen** (Review 2026-10-19) — das Modell ergaenzt
      angeschnittene Woerter aus anderen Scans desselben Objekts und normalisiert dabei
      (`o:szd.1056`). 318 Seiten in 187 Objekten sind laut Modellnotiz Ausschnitte/Detailaufnahmen.
      Entscheiden: nur Sichtbares mit Marker oder kenntlich ergaenzen (Annotationsprotokoll §8 Nr. 6).
      Befund → Fehlersammlung, Befund 3
- [ ] **Stempel und Randnotizen: Prompts ans Annotationsprotokoll angleichen** (Review 2026-10-19) —
      Gruppen C, H, I schicken Stempel/Annotationen in die Notizen, Protokoll §3.5/§4.2 verlangt
      `[Marginalie:]`/`[Stempel:]` im Text; Gruppe F kennt keine Vermerke. Bleistiftzusaetze fehlen
      (`o:szd.2745`, `o:szd.2759`, `o:szd.263`). Befund → Fehlersammlung, Befund 5
- [ ] **Notation fuer Umstellungen und Setzer-Korrekturzeichen** (Review 2026-10-19) — Kringel mit
      Versetzungslinie wird zu einer `(` (`o:szd.2759`). Annotationsprotokoll §8 Nr. 7, danach
      Gruppe F und `marker_enrich.py` (`<transpose>`). Befund → Fehlersammlung, Befund 6
- [ ] **Stellen zur Expertenrueckfrage markieren** (Review 2026-10-30) — Passagen in Zweigs
      Handschrift, die beim Gegenlesen nicht lesbar sind, fuer die Fachexpert:innen fuer Zweigs
      Handschrift (Literaturarchiv Salzburg) flaggen; neben dem Review-Status, nicht als eigener Status. Achtung: `handle_approve()`/`handle_edit()` ersetzen
      `review` komplett, die Markierung braucht ein eigenes Feld. Beispiel `o:szd.2215`.
      Vorschlag → `reports/issue-expertenrueckfrage.md` (Issue #2)

#### 4b: Quality Signals & Batch
- [~] Alle Sammlungen transkribieren. Lebensdokumente 100%, Korrespondenzen 100%. Fortschritt → `--dry-run`.
- [ ] **Neulauf der unvollständigen Transkriptionen, zurückgestellt** (Projektleitung 2026-12-17, nicht dringend)
      - Umfang am 2026-12-17: 67 Objekte, 1.784 an das Modell übergebene, aber ungelesene Scans,
        davon 1.315 Handschrift. Vor einem Lauf Leerseiten und die im Dezember nachgelesenen Seiten
        abziehen ([[tei-working-edition]]). Frühere Zählung und Ursachen in `reports/pipeline-totalausfaelle.md`.
      - Modell: `gemini-3.1-flash-lite-preview` ist seit 2026-05-25 abgeschaltet, `HTR_MODEL` muss
        umgestellt werden. Vorgeschlagen ist `gemini-4-hydrogen`, zuvor ein Test an den 20 Seiten
        des A/B/C-Experiments gegen `gemini-4-carbon`. Für historische Handschrift fehlt ein Beleg
        für beide Modelle.
      - Voraussetzungen: gültiger Schlüssel in `.env` (der bisherige wurde mit 401 abgewiesen), Bild-Backup
        und Freigabe von Aufrufzahl und Kosten durch die Projektleitung. Grundlast bei `--chunk-size 20`
        rund 260 Aufrufe, mit Wiederholungen mehr. `--force` läuft über das ganze Objekt.
      - Bildlücken: Am 2026-11-10 fehlten im Backup Scans bei `o_szd.267` (107 von 232 vorhanden),
        `o_szd.939` (99 von 427), `o_szd.231` (189 von 195), `o_szd.351` (232 von 234) und
        `o_szd.227` (184 von 185). Ein Lauf meldet danach trotzdem `complete`. Vorher neu prüfen.
      - Agenten sind kein Ersatz, der Pilot verfehlte das Kriterium ([[evaluation-results]] §10).
- [ ] **Exporte der 67 Objekte neu erzeugen** — `_page.json` und `_mets.xml` stammen vom alten Stand (keine Seiten bzw. ungelesene Scans als `blank`). Nur auf einem Rechner mit Backup: ohne Backup faellt u.a. `rights` aus `metadata.json` still weg
- [ ] **Page-JSON korrigierter Objekte neu erzeugen** (Befund 2026-12-22). Bei den meisten approbierten
      Objekten mit korrigierten Seiten steht in `_page.json` noch der Text vor der Korrektur, bei
      `o:szd.316` auf den Seiten 3, 5, 21, 24 und 32. Ergebnisdatei und Viewer-Daten von `o:szd.316`
      stimmen überein. Es genügt ein neuer Export der geprüften Fassung auf einem Rechner mit
      Bild-Backup, eine erneute menschliche Korrektur ist nicht nötig. Ob `_mets.xml` und TEI
      dieser Objekte ebenfalls älter sind, ist nicht geprüft
- [ ] **Veraltete Signale nach Korrekturen** — `serve.py` rechnet `quality_signals` nach einem Edit nicht neu; bei 21 approbierten Objekten passen Zeichenzahlen, Marker, teils `page_types` nicht mehr zum Text. Entscheiden: nach Edit neu berechnen, oder Signale bewusst als Stand der Maschinenfassung einfrieren
- [ ] quality_signals-Schwellenwerte anhand GT kalibrieren
- [ ] **Paraphrasen bei Konfidenz `high` erkennen** (Review 2026-10-19) — Fraktur-Drucke werden
      plausibel umgedichtet (`o:szd.2745` S. 1 durchgehend, `o:szd.2759`), kein Signal schlaegt an.
      Vorschlag: `verify.py` gezielt auf Fraktur-Drucke; Gruppe F nennt nur Antiqua. Neulauf
      `o:szd.2745`. Befund → Fehlersammlung, Befund 4
- [ ] **Empfehlung aus dem A/B/C-Experiment entscheiden** (Session 25b, 2026-06-09, [[journal]]) —
      das Experiment empfahl fuer Handschrift `gemini-3-flash` als Basismodell und ein Feld
      `uncertain_words` als Review-Signal. Beides ist nicht umgesetzt: `HTR_MODEL` steht weiter auf
      `gemini-3.1-flash-lite-preview` (`pipeline/config.py`), der AAL-Batch vom 2026-06-10 lief mit
      Flash Lite, `uncertain_words` kommt in Prompts, Schema und Code nicht vor. Eine Entscheidung
      gegen die Empfehlung ist nicht dokumentiert. Grundlage war ein kleines Test-Set (6 Objekte,
      20 Seiten), agentisch am Faksimile ausgewertet. Die Entscheidung liegt bei der Projektleitung

#### 4c: Layout
- [~] Layout-Batch: Visuelle Verifikation Welle 2 ausstehend, dann Batch ueber ~1300 Objekte.

### Phase 5: Export & Austauschformate

- [ ] GAMS-Reingest-Test mit METS/MODS-Output

#### teiCrafter-Integration

Für die lokale SZD-Ableitung ist der TEI-Durchlauf in [[tei-working-edition]] dokumentiert. Die Liste im isolierten Browser enthält den ganzen Kandidatenbestand. Der Test an ausgewählten Dateien prüft eine Änderung am Dateiende, Download und erneutes Öffnen. Eine fachliche Korrektur im laufenden Editor, das dauerhafte Speichern am ursprünglichen Ort und der anschließende Reingest sind damit noch offen. Die folgenden Aufgaben betreffen den separaten JSON-Import.

- [ ] teiCrafter-Repo: JSON-Import in Step 1 einbauen
- [ ] teiCrafter-Repo: Sprachen (en/fr/it/es) und Epoche (20c) ergaenzen
- [ ] teiCrafter-Repo: DTABf-Schema um gap/del/add/stamp/table/cb erweitern
- [ ] teiCrafter-Repo: SZD-Mapping-Templates einfuegen (3 Templates)

### Phase 6: DIA-XAI-Bewertung (ab Oktober 2026)

- [ ] Transkriptionsergebnisse als Input fuer Expert-in-the-Loop-Workflow
- Die frühere EQUALIS-Evaluierung entfiel am 18. Juli 2026. Hintergrund in [[dia-xai-integration]] §5.

### FAIR4RS: offene Maßnahmen

Befund vom 2026-07-23 und Umsetzungsstand in `reports/fair4rs-verification-2026-07-23.md`. Dual-Licensing, `CITATION.cff`, `codemeta.json`, Description und Topics sind seit `2641b28` umgesetzt.

- [ ] Versionierte Releases mit Tags (F1.2)
- [ ] Zenodo-Release mit DOI, sobald der Stand veröffentlichungsreif ist (F1, A2)

### Aus dem Journal übernommene Punkte

Diese Punkte standen bis zur Verdichtung vom 2026-10-28 nur im Journal. Ihr Datum nennt den Eintrag, ob sie inzwischen erledigt sind, ist ungeprüft.

- [ ] `import_reviews.py` kann `status: "reviewed"` schreiben, einen Wert außerhalb der Vertrauensstufen. Einordnen oder entfernen (2026-07-30).
- [x] `gt_verified` ist implementiert, aber von keinem Objekt belegt (2026-07-30). Erledigt, `o_szd.2220` und `o_szd.3202` haben den Status.
- [ ] `schemas/page-json-v0.2.json` lässt bei `review.status` nur `approved` und `agent_verified` zu. Ein neuer Page-JSON-Export eines Objekts mit `gt_verified` würde die Schemaprüfung nicht bestehen. Vor dem Neuexport das Schema ergänzen oder den Status abbilden (2026-12-23).
- [ ] Ablage von `SETUP-REVIEW.md` und `SETUP-REVIEW-KURZ.md` im Root, Entscheidung der Projektleitung (2026-07-30).
- [ ] Sprachfeld der AAL-Objekte in GAMS und Cirilo fachlich klären, weil Cirilo pauschal „Deutsch“ setzt (2026-06-10). Die übrigen AAL-Restpunkte stehen in `reports/aal-ingest-restliste.md`.
- [ ] RelaxNG-Validierung der TEI-Ausgabe gegen das offizielle TEI-Schema (2026-04-03).
- [ ] Layout-Analyse: Sachfotos als `page.type=photograph` erkennen (2026-04-03).
- [ ] Offene Fragen vom 2026-04-03: Bildgröße vor dem API-Call, Text auf falscher Seite bei Typoskripten mit Rückseiten, Zuordnung der `correspDesc`-Einträge zu Einzelbriefen, Kalibrierung der Verification-by-Vision gegen Ground Truth, Precision und Recall von `language_mismatch`.

Aktuelle Zahlen liefern `docs/catalog.json` und `python pipeline/transcribe.py --all --dry-run`.

## Offene Entscheidungen und Abhängigkeiten

Die Entscheidungen liegen bei der Projektleitung, zum Teil gemeinsam mit der Projekt-Reviewer:in, und stehen als Aufgaben in Phase 4.

- Editorische Regeln für Abbildungen und undefinierte Klammern, Text am Bildrand von Detailaufnahmen und Umstellungen, jeweils vor den Prompt- und Konverteränderungen ([[transcription-guidelines]] §8).
- Neuberechnung der Signale nach Korrekturen oder ihr bewusstes Einfrieren als Stand der Maschinenfassung.
- Empfehlung aus dem A/B/C-Experiment (Basismodell für Handschrift, `uncertain_words`).
- Label-Vokabular und Kompetenzgrundlage einer Freigabe ([[governance]] §5–6, [[review-findings]] B-08).
- Normalisierungsprofil, Aggregation und blind transkribierte Vergleichsmenge der CER, nach dem Entwurf in [[transcription-verification]], Abschnitt Normalisierungsprofil und Aggregation der CER (Entwurf). Die blinde Vergleichsmenge ruht, weil dafür niemand zur Verfügung steht (2026-12-17). Beide Berichtsskripte verwenden bereits die Summe der Referenzzeichen als Nenner. `report_cer_confirmed.py` misst die CER gegen die menschlich korrigierte Referenz, vermutlich eine Untergrenze.
- Einführung eines getrennten `source_check_status` neben `review.status` für neue Review-Artefakte ([[specification]], Review-Modell).

Neuläufe und Neuexporte brauchen API-Key und lokales Bild-Backup; ohne Backup fällt unter anderem `rights` aus `metadata.json` still weg. Die teiCrafter-Aufgaben liegen im teiCrafter-Repository. Phase 6 hängt am Start des DIA-XAI-Pilotprojekts ([[dia-xai-integration]]).
