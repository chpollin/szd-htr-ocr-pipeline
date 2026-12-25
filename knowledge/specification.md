---
title: "Specification"
aliases: [stats-dashboard, "Statistik-Dashboard"]
project:
  name: "SZD OCR/HTR Pipeline"
  repository: "https://github.com/chpollin/szd-htr-ocr-pipeline"
method:
  name: "Promptotyping"
  url: "https://dhcraft.org/Promptotyping/"
template:
  name: "Vorlage Specification"
  version: 0.3
  url: "https://dhcraft.org/Promptotyping/promptotyping-document/specification"
  alias: "https://dhcraft.org/Promptotyping/#promptotyping-document-specification"
status: active
language: de
created: 2026-10-28
updated: 2026-12-25
authors: [Christopher Pollin]
related:
  - "[[project]]"
  - "[[data]]"
  - "[[architecture]]"
  - "[[transcription-verification]]"
  - "[[governance]]"
---

# Specification

Die Pipeline und ihr Viewer sollen den Nachlass diplomatisch transkribieren, den Prüfstatus je Objekt sichtbar halten und die Ergebnisse in Archivformate überführen. Anforderungen und Review-Modell ändern sich selten und nur durch Entscheidung der Projektleitung, der Funktionsumfang wächst mit dem Viewer, und das Entscheidungslog wächst monoton.

## Anforderungen

### Funktionale Anforderungen

- FR-01: Die Pipeline transkribiert jedes Objekt mit allen Bildern in einem Aufruf, Objekte mit mehr als 20 Bildern in Chunks mit anschließendem Merge. Akzeptanzkriterium: Seitenzahl des Ergebnisses gleich Bildzahl, sonst `page_image_mismatch` oder `transcription_status` partial/failed.
- FR-02: Jedes Objekt erhält eine Prompt-Gruppe A–I automatisch aus den TEI-Metadaten (`resolve_group()`), mit optionalem Objekt-Prompt als Override. Akzeptanzkriterium: Korrespondenzen und Briefkonvolute immer Gruppe I, Konvolute G, Fallback Handschrift.
- FR-03: `quality_signals.py` berechnet regelbasierte Signale je Objekt und setzt `needs_review` als Triage. Akzeptanzkriterium: Signalschwellen in `pipeline/test_quality_signals.py`, Signalkatalog in [[transcription-verification]] §2.
- FR-04: Der Prüfstatus wird je Objekt im `review`-Block geführt (siehe Review-Modell). Akzeptanzkriterium: Übergänge der Review-API in `tests/test_trust_tiers.py`.
- FR-05: Jede Korrektur bewahrt den Maschinenzustand. Akzeptanzkriterium: `transcription_llm` wird beim ersten Edit gesetzt und danach nie überschrieben, `edit_history` protokolliert jede Änderung.
- FR-06: Page-JSON v0.2 wird aus Ergebnis, Layout und TEI-Metadaten exportiert. Akzeptanzkriterium: alle `results/*/*_page.json` validieren gegen `schemas/page-json-v0.2.json` (`tests/test_page_json_schema.py`).
- FR-07: PAGE XML entsteht aus OCR und Layout. METS/MODS nutzt die OCR-Ergebnisse, TEI-Metadaten, Bildinformationen und gegebenenfalls PAGE XML. Akzeptanzkriterium: gleicher Eingabestand ergibt gleiche Ausgabe ohne Modellaufruf.
- FR-08: Der öffentliche Viewer ist schreibgeschützt; Bearbeitung und Freigabe stehen nur im lokalen Betrieb mit `pipeline/serve.py` zur Verfügung. Akzeptanzkriterium: ohne erfolgreiche Antwort von `GET /api/status` bleiben Bearbeitungselemente verborgen (`tests/test_viewer_browser.py`).

- FR-09: Text steht bei dem Scan, von dem er stammt. Akzeptanzkriterium: `transcribe.py` ordnet nach dem vom Modell genannten Bildnamen zu, eine nicht eindeutige Zuordnung ist als `page_assignment_unclear` gekennzeichnet (`tests/test_transcribe.py`).
- FR-10: Ein neuer Lauf ersetzt keine menschliche Arbeit. Akzeptanzkriterium: korrigierte, geprüfte oder mit einer Rückfrage versehene Objekte werden auch mit `--force` übersprungen, und ein Lauf mit weniger Text lässt das vorhandene Ergebnis stehen (`tests/test_transcribe.py`).

### Nicht-funktionale Anforderungen

- NFR-01: Diplomatische Transkription ohne Normalisierung und ohne Korrektur. Maßstab: Markup nach [[transcription-guidelines]].
- NFR-02: Tests und Exporte laufen ohne API-Key und ohne lokales Bild-Backup. Maßstab: `python -m pytest tests/ pipeline/`.
- NFR-03: Der Viewer kommt ohne Laufzeit-CDN und ohne Build-Schritt aus. Maßstab: Schriften unter `docs/lib/fonts/`, Projektseite und Hilfe als HTML in `docs/index.html`.
- NFR-04: Bilder werden direkt von GAMS geladen, das Repository hält keinen Bildspeicher. Maßstab: `<img src>` auf GAMS-URLs.
- NFR-05: Eingaben an Vertrauensgrenzen werden validiert und Ausgaben escaped. Maßstab: Bedrohungsmodell in [[architecture]] §Sicherheit.

## Review-Modell

Drei Status in der Anzeige, vier gespeicherte Stufen (Entscheidung der Projektleitung 2026-06-10), dazu ein Vermerk für Freigaben ohne festgehaltene Prüfende (Entscheidung der Projektleitung 2026-12-22).

| Status (Anzeige) | Status im JSON | Bedeutung |
|---|---|---|
| Mensch-geprüft | `gt_verified` oder `approved` | Am Faksimile gegengelesen, bei Bedarf korrigiert. Gilt als verifiziert und Ground-Truth-fähig. Approve heißt gegengelesen, nicht überflogen. |
| Agent-geprüft | `agent_verified` | Der Status dokumentiert eine agentische Prüfung. Ob eine bestimmte Korrektur in der vorliegenden Fassung steht, ist am Textvergleich zu prüfen. Die menschliche Abnahme bleibt offen. Gegenprobe in [[evaluation-results]] §9.8. |
| Ungeprüft | kein `review`-Block | Nur Pipeline-Selbsteinschätzung. `needs_review` ist Triage innerhalb dieser Stufe und kein eigener Status. |

Trägt ein `review`-Block `reviewer_recorded: false`, zeigt der Viewer „Freigegeben, Prüfende:r nicht festgehalten“ und keinen Namen. Das Prüfwerkzeug setzte bis zum Commit `4c81570` vom 2026-07-28 ohne Nachfrage einen festen Namen ein, `reviewed_by` belegt bei diesen Freigaben deshalb nicht, wer geprüft hat. Status, Name und Zeitpunkt bleiben gespeichert. Solche Objekte zählen nicht als Mensch-geprüft und gehen weder in die CER noch in den eingefrorenen Referenzbestand ein. Der Vermerk entfällt, sobald jemand das Objekt mit ausdrücklich genanntem Namen erneut freigibt (`reviewer.record_reviewer()`). Maßstab: `tests/test_trust_tiers.py`.

### Status nach einer Korrektur

Speichern und Freigeben sind getrennte Handlungen (Entscheidung der Projektleitung, 2026-12-25). Eine Korrektur speichert nur den Text. Freigegeben wird nur über „Approve“ oder „GT Verify“. Bis zum 2026-12-24 setzte jede Korrektur das ganze Objekt auf `approved`. Die damals so entstandenen Freigaben bleiben gültig und sind an der Datei nicht von ausdrücklichen zu unterscheiden.

| Stand vor der Korrektur | Stand danach |
|---|---|
| ungeprüft | bleibt ungeprüft |
| `approved` | bleibt `approved` mit Name und Zeitpunkt der Freigabe, `corrected_at` hält die Korrektur fest, der Viewer zeigt „danach korrigiert“, bis jemand erneut freigibt |
| `gt_verified` | wird `approved` mit `previous_status: gt_verified` und `corrected_at`, weil die zeichengenaue Bestätigung für den geänderten Text nicht mehr gilt; „GT Verify“ stellt sie wieder her |
| `agent_verified` | bleibt `agent_verified` mit `corrected_at` |

Jede Prüfung hält in `text_fingerprint` fest, auf welchen Text sie sich bezieht. Git führt eine Freigabe und eine Korrektur desselben Objekts von zwei Rechnern ohne Konflikt zusammen, wenn das Objekt vorher keinen Review-Block hatte. `publish.py` erkennt das an der Prüfsumme und vermerkt die Korrektur nach denselben Regeln, und ein Test weist einen Stand ab, in dem der Vermerk fehlt.

„Freigabe zurücknehmen“ entfernt eine menschliche Freigabe. Lag davor eine Agent-Prüfung, gilt wieder diese (`before_approval`). Die Übergänge für den zweiten, dritten und vierten Fall hat der ausführende Agent am 2026-12-25 festgelegt, damit eine vergebene Freigabe erhalten bleibt und eine spätere Änderung sichtbar ist.

### Rückfragen

Eine Stelle, die jemand mit Kenntnis der Handschrift ansehen soll, wird über „Rückfrage“ markiert (Issue 2). Die Rückfragen stehen als Liste `consult` neben dem `review`-Block, damit ein Objekt freigegeben und eine einzelne Stelle zugleich offen sein kann. Jeder Eintrag nennt Seite (`page_position`), Notiz, anfragende Person und Zeitpunkt, nach der Erledigung zusätzlich Antwort, antwortende Person und Zeitpunkt. Erledigte Einträge bleiben erhalten. Offene Rückfragen erscheinen am Objekt, im Katalogfilter „Rückfrage offen“ und lesend auch in der öffentlichen Ansicht. Auf die CER wirken sie nicht.

Die gespeicherten `review.status`-Werte bleiben unverändert, die Zusammenfassung zu drei Status geschieht in der Anzeigeschicht (`docs/app.js`). CER-Referenz sind menschlich geprüfte Texte, die CER gegen sie ist vermutlich eine Untergrenze, weil an der Modellfassung korrigiert wurde ([[evaluation-results]], „Reichweite der menschlichen Prüfungen“). Wer welchen Status setzen darf, regelt [[governance]]; die Außenbeschreibung für Gutachtende steht in `README.md` unter "Trust tiers and verification provenance".

Je Seite führt das Ergebnis zwei Datenströme. `transcription` ist die Arbeitsfassung, `transcription_llm` der unveränderliche Roh-Output des Modells, gesetzt beim ersten Edit und für den Altbestand am 2026-06-10 nachgetragen. `edit_history` protokolliert jede Änderung. Die CER aus Korrekturen berechnet `python pipeline/report_cer_from_edits.py` nach `reports/cer-from-edits.md`.

Für neue Review-Artefakte bleibt ein eigener Status des direkten Abgleichs am Faksimile, `source_check_status`, vom Review-Status (`review.status`) getrennt. Diese Vorgabe stand bis zum 2026-12-10 nur im Vault-Projektdokument zu SZD-HTR. Umgesetzt ist sie nicht, weder Schema noch Ergebnisdateien noch `serve.py` kennen das Feld. Ein kontrolliertes Vokabular wäre etwa `unchecked`, `source_checked` und `source_mismatch`. Daraus lässt sich ableiten, dass im bestehenden Modell `approved` beide Aussagen zugleich trifft, den Abgleich am Faksimile und die fachliche Annahme, was die Beobachtung in [[governance]] §1 und den Vorschlag `review.basis` in [[governance]] §5 berührt. Ob und in welcher Form das Feld eingeführt wird, ist offen ([[plan]], Offene Entscheidungen und Abhängigkeiten).

## Epics und User Stories

### Epic 1: Prüfen und Freigeben am Faksimile

#### Transkription gegenlesen und freigeben

*Als Reviewer:in, die ein Objekt am Faksimile prüft, will ich die Transkription korrigieren und freigeben, damit geprüfter Text als Referenz und für den Export zur Verfügung steht.*

Validierung: validiert durch Entscheidung der Projektleitung am 2026-06-10 (Review-Modell)

Ableitung:
- Anforderung FR-04, FR-05, FR-08
- Komponente [[architecture]] §Komponenten (`serve.py`, `docs/app.js`)
- Begriffe [[INDEX]] Trust tier, Review-Status

#### Gruppenzuweisung im Review ändern

*Als Reviewer:in, die eine falsch zugeordnete Prompt-Gruppe bemerkt, will ich die Gruppe im Review ändern oder vorschlagen, damit das Objekt mit dem passenden Prompt neu transkribiert werden kann.*

Validierung: aufgeworfen von der Projekt-Reviewer:in am 2026-07-25 ([[review-findings]] B-02), Umsetzung offen

Ableitung:
- Anforderung FR-02
- Komponente `resolve_group()` in `pipeline/tei_context.py`

### Epic 2: Nachvollziehbarkeit für Lesende von außen

#### Behauptung gegen Code und Daten prüfen

*Als Gutachter:in, die eine Aussage über die Pipeline prüft, will ich vom Prüfstatus eines Objekts zu Verfahren, Code und Messbericht gelangen, damit ich die Aussage ohne Rückfrage nachrechnen kann.*

Validierung: Annahme (Proxy: Projektleitung), Effekt: to be observed, Auflösung: erste externe Begutachtung

Ableitung:
- Anforderung FR-04, NFR-02
- Dokumente [[transcription-verification]], `reports/`
- Begriffe [[INDEX]] Trust tier

## Funktionsumfang

### Katalog

Zweck. Auffinden und Priorisieren von Objekten.

Datengrundlage. `docs/catalog.json`, gebaut von `pipeline/build_viewer_data.py`.

Interaktion. Filter als deklaratives Registry (`FILTER_DEFS` in `docs/app.js`): Sammlung, Bestandseinheit oder Konvolut (nur Korrespondenzen und Briefkonvolute über `config.UNIT_TERMS`; Feld `unit` ist die Signatur ohne letztes Punkt-Segment, `derive_unit()` in `build_viewer_data.py`), Typ, Status und Hinweis. Ein neuer Filter ist ein Registry-Eintrag plus `<select>` in `index.html`. Auf schmalen Bildschirmen stehen die Filter hinter einer Schaltfläche. Gesetzte Filter erscheinen immer über der Tabelle. Eine Lieferung findet die Suche nach ihrem Kürzel, nach der Selbsteinschätzung des Modells wird nicht gefiltert, weil sie nicht diskriminiert.

Status und Hinweis sind getrennt modelliert. Der Status sagt, wer ein Objekt geprüft hat. Jedes Objekt hat genau einen der vier Werte aus `STATUS`, bestimmt in `statusOf()`. Ein Hinweis (`NOTES`) sagt, was sonst zu wissen ist, ändert den Status nie und kann mehrfach vorkommen: Qualitätssignal insgesamt oder einzeln, danach korrigiert, Rückfrage offen, Ground Truth. Die gespeicherten Werte von `review.status` sind davon unberührt. Ältere Adressen, die beides in `review_status` mischten oder `reason` nennen, werden übersetzt.

Über der Tabelle stehen in einer Zeile die Trefferzahl und die Zahl der Objekte je Status, darunter ein Balken mit den Anteilen. Diese Zahlen gelten innerhalb der übrigen Filter, ein Klick wählt den Status und behält die anderen Filter. Die Zeile ist zugleich die Legende der Spalte Status, die nur Icons mit Tooltip zeigt. Ein Qualitätssignal ist grau, sobald das Objekt geprüft ist. Im Viewer stehen die Wörter dabei. Die Seitenzahl steht als „N S." in der Typ-Spalte.

Grenzen. Der Katalog aggregiert Objektzustände und berechnet keinen Qualitätsscore.

### Viewer und Bearbeitung

Zweck. Faksimile und Transkription Seite für Seite vergleichen, lokal korrigieren und freigeben.

Datengrundlage. `docs/data/{collection}.json`, Bilder von GAMS.

Interaktion. Objekt- und Seitennavigation getrennt, Layout-Overlay (Taste L), Vergleich mit der Modellfassung (`transcription_llm`) und dem Zweitmodell und im Bearbeitungsmodus eine Markup-Leiste, die die Marker regelkonform setzt. Die Editionsrichtlinien stehen auf der Projektseite.

Anordnung. Eine Zeile über dem Faksimile nennt das Objekt und enthält alle Bedienelemente, sie bricht nur um, wenn der Platz fehlt. Alle Icons kommen aus dem SVG-Sprite in `index.html`. Unter dem Text stehen Prüfstatus, Hinweise und der Vergleich. Umfang, Modell, Notiz und Selbsteinschätzung des Modells sind unter „Details“ eingeklappt, weil sie beim Lesen selten gebraucht werden und die Selbsteinschätzung gute und schlechte Texte nicht unterscheidet.

Fehlende Inhalte. Eine unbekannte Objektadresse zeigt nur den Hinweis „Objekt nicht gefunden“ mit Link zum Katalog. Scans unter `/local-image/` liefert allein `serve.py`. Die öffentliche Ansicht lädt sie weder im Viewer noch als Vorschaubild im Katalog. Der Viewer nennt stattdessen, dass kein öffentliches Faksimile verfügbar ist. Lädt ein Bild von GAMS nicht, steht an seiner Stelle, dass es auf dem Server fehlt oder der Server nicht erreichbar ist.

Lokaler Prüfstand. Neben `serve.py` übernimmt der Viewer beim Öffnen eines Objekts Text und Prüfstand aus `results/`. Hat inzwischen jemand anderes das Objekt geändert, wird eine Korrektur abgelehnt, auch nach einem Neuladen. Den Stand erkennt `serve.py` an einem Fingerabdruck von Text, Notizen und Prüfstatus (`revision`), deshalb fällt auch eine Änderung durch ein Skript auf.

Nicht gespeicherte Texte. Ein Text liegt nur so lange im Browser, bis `serve.py` ihn gespeichert hat. Ein abgelehnter Text bleibt dort erhalten, auch wenn mehrere Fenster an demselben Objekt oder derselben Seite arbeiten. Haben zwei Fenster je einen Text zu derselben Seite, zeigt der Viewer nach dem Neuladen den zuletzt geschriebenen, der andere erscheint, sobald dieser gespeichert oder verworfen und die Seite neu geladen ist. Speichern, Zurücksetzen und Freigeben laufen je Objekt nacheinander. Approve und GT Verify speichern nicht gespeicherte Texte des Objekts mit. Gehört einer davon zu einem älteren Stand, wird nicht freigegeben. „Seite zurücksetzen“ verwirft zuerst einen nicht gespeicherten Text und holt danach den Text vor der ersten Korrektur seit dem Laden zurück, der wie eine Korrektur zu speichern ist. „Alles verwerfen“ betrifft nur nicht gespeicherte Texte und fragt vorher nach. Beim Neuladen oder Schließen bleibt getippter Text im Browser. Kann der Browser ihn nicht ablegen, warnt er vor dem Schließen, und die Meldungen nennen es.

Freigegebener Stand. Eine Freigabe gilt für den Stand, der beim Klick auf dem Bildschirm steht. Hat ihn inzwischen jemand anderes geändert, wird nicht freigegeben, sondern der neue Stand angezeigt. Die nächste Freigabe in diesem Fenster fragt dann nach und nennt die Seiten mit geändertem Text. Erst eine gelungene Freigabe hebt die Nachfrage auf. Eigene Speicherungen desselben Fensters gelten als gesehen. Solange ein Objekt lokal lädt, ist die Ansicht nicht bedienbar, weil noch der vorige Inhalt zu sehen ist.

Grenzen. Speichern und Freigeben nur im lokalen Betrieb. Die Ansicht auf dem Telefon dient dem Suchen und Lesen. Dort entfallen Objektwechsel, Einpassen und Layout-Regionen.

### Statistikseite (entfernt)

Die Statistikseite ist seit dem 25. Dezember 2026 auf Entscheidung der Projektleitung entfernt. Den Prüfstand zeigt der Balken im Katalog, einzelne Qualitätssignale zeigt der Filter „Hinweise“. Auswertungen je Gruppe und Sammlung gibt `pipeline/quality_report.py` aus. Die frühere Fassung steht in Commit `89ce04d`. Die Adresse `#stats` führt zum Katalog.

Welche Signale `needs_review` auslösen, wie sie definiert sind und welche Precision gemessen wurde, steht in [[transcription-verification]] §2. Informativ ohne Review-Auslösung bleiben `duplicate_pages` und `marker_density`. Für die beiden CER-Berichte wird die Summe der Levenshtein-Distanzen durch die Summe der normalisierten Referenzzeichen geteilt. Bei leerem Nenner ist die Rate undefiniert. Korrigierter Arbeitstext und bestätigte Referenz ergeben unterschiedliche Vergleichsmengen.

### Projektseite

Zweck. Auf einer Seite erklären, was das Projekt ist, wie die Texte entstehen, was die Zeichen bedeuten (Editionsrichtlinien) und wie man den Viewer bedient. Im Menü heißt sie „About“. Die Wissensbasis ist seit dem 2026-12-17 kein Teil der veröffentlichten Webansicht und wird auf GitHub verlinkt.

Datengrundlage. Deutscher Text in `docs/index.html`, Umfang und Zahl der geprüften Objekte aus `catalog.json`. Die README bleibt die technische Anleitung auf GitHub und wird nicht mehr dargestellt.

Interaktion. `#about`, mit der Hilfe als Abschnitt unter `#help`. Alte Lesezeichen auf `#knowledge` führen auf die Projektseite.

Grenzen. Ändern sich Verfahren oder README, ist die Seite von Hand nachzuziehen.

## Ausgabeformate

Jedes Ergebnis liegt unter `results/{collection}/{object_id}_{model}.json`:

```json
{
  "object_id": "o_szd.100",
  "collection": "lebensdokumente",
  "group": "typoskript",
  "model": "gemini-3.1-flash-lite-preview",
  "metadata": { "title": "...", "language": "...", "images": ["https://gams.uni-graz.at/..."] },
  "context": "## Dieses Dokument\n- Titel: ...",
  "result": {
    "pages": [
      {"page": 1, "transcription": "...", "notes": "...", "type": "content"},
      {"page": 2, "transcription": "", "notes": "Rueckseite, leer.", "type": "blank"}
    ],
    "confidence": "high | medium | low"
  },
  "quality_signals": { "version": "...", "needs_review": false, "..." : "..." },
  "review": { "status": "gt_verified | approved | agent_verified", "reviewed_by": "...", "reviewed_at": "...", "..." : "..." },
  "consult": [ { "page_position": 1, "note": "...", "requested_by": "...", "requested_at": "..." } ]
}
```

- `page.type` ist `content`, `blank` oder `color_chart`, gesetzt von `quality_signals.py`, Schema in `schemas/page-json-v0.2.json`.
- `quality_signals` trägt die Signale und `transcription_status` (complete, partial, failed); Katalog und Version stehen in [[transcription-verification]] §2.
- `review` und `consult` sind optional und werden von `serve.py` geschrieben, `review` auch von der Agent-Verifikation.
- `quality_signals` beschreibt die Ausgabe des Modells und wird nach einer Korrektur nicht neu berechnet. Seitentypen und Zeichenzahlen können bei korrigierten Objekten deshalb vom Text abweichen.

Daraus entstehen zwei komplementäre Formate. Page-JSON v0.2 (`*_page.json`) ist das interne Arbeitsformat mit Text, Layout und deskriptiven Metadaten nach Dublin Core und Materialtypologie, Koordinaten optional, exportiert von `pipeline/export_page_json.py` und beschrieben in [[page-json-architecture]]. METS/MODS mit PAGE XML 2019 ist das Archiv- und Austauschformat für GAMS, Transkribus, eScriptorium und teiCrafter, exportiert von `pipeline/export_pagexml.py` und `pipeline/export_mets.py` und beschrieben in [[architecture]]. Die beiden Exportwege lesen die Quelldaten getrennt, wie in FR-07 beschrieben.

## Entscheidungen

### Grundsatzentscheidungen

Diese Festlegungen gelten seit dem Aufbau der Pipeline; ihr Datum ist im Einzelnen nicht festgehalten.

- Gemini 3.1 Flash Lite war das primäre VLM, weil es günstig, schnell und multimodal ist. Seit seiner Abschaltung hat die Pipeline kein voreingestelltes Modell ([[plan]] 4b).
- Bilder gehen ohne Preprocessing an die API.
- Alle Bilder eines Objekts gehen an die API, auch Leerseiten, weil Zweigs Schreibpraxis unregelmäßig ist. Die Seitentyp-Klassifikation erfolgt post-hoc.
- Qualitätssignale ersetzen die Selbsteinschätzung des Modells, weil diese empirisch nicht diskriminiert.
- Diplomatische Transkription ohne Normalisierung, Markup `[?]` unsicher, `[...]` unleserlich, `~~...~~` gestrichen, `{...}` eingefügt.
- Bilder kommen direkt von GAMS, das Repository hält keinen Bildspeicher.
- Zwei Ausgabeformate, Page-JSON intern und METS/MODS mit PAGE XML extern.

### Entscheidungslog

| Datum | Entscheidung | Begründung |
|---|---|---|
| 2026-04-01 | Pilot vor vollem GT-Sample | CER unbekannt, Sample-Design ohne Pilot ist blind |
| 2026-04-01 | quality_signals sofort | Kostet nichts, braucht kein GT, bietet Triage für Batch |
| 2026-04-01 | Cross-Model: Agreement-First | Unabhängige Doppeltranskription methodisch sauberer |
| 2026-04-01 | Claude Sonnet als zweites Modell | Maximale Diversität zu Gemini, starke Baseline, moderate Kosten |
| 2026-04-01 | Gezieltes Sample statt voller Batch | 10 je Gruppe reicht für group_text_density und Gruppenvergleich |
| 2026-04-01 | quality_signals v1.2: Leerseiten-Klassifikation | VLM erkennt Leerseiten und Farbskalen in Notes, Post-Processing statt Pre-Filtering |
| 2026-04-01 | DWR statt PPPL als GT-freie Metrik | Keine schwere Dependency (transformers), wissenschaftlich fundiert (Springmann 2016) |
| 2026-04-01 | Modellkonsensus statt manuellem GT | Zhang et al. 2025 (ICLR 2026): drei Modelle und Judge skalierbarer als 30 Objekte manuell |
| 2026-04-01 | Gemini 3 Flash als Modell B | Stärker als Flash Lite, gleiche API, kein Provider-Wechsel |
| 2026-04-02 | word_overlap und effective_cer statt CER allein | CER bestraft Reading-Order-Divergenz, Jaccard auf Wortmengen ist robust |
| 2026-04-02 | Vier statt drei Konsensus-Stufen | „review" als Zwischenstufe für 75–90 % word_overlap |
| 2026-04-02 | Gemini Pro als drittes GT-Modell | Gleiche API, stärkstes Gemini-Modell |
| 2026-04-02 | Pilot übersprungen | Modellkonsensus-Validierung und GT-Pipeline beantworten die Pilotfragen empirisch |
| 2026-04-02 | Pre-rendered Markdown statt Client-Side | Keine Laufzeit-Dependencies, Wikilinks zur Build-Zeit aufgelöst |
| 2026-04-02 | Chunking statt Downscaling | Volle Bildauflösung, 20 Bilder je Chunk sicher unter dem API-Limit |
| 2026-04-02 | Objekt-Prompts als vierte Schicht | Spezialfälle ohne Änderung des Gruppen-Prompts lösbar |
| 2026-04-02 | serve.py statt localStorage | Pipeline-JSONs als einzige Quelle der Wahrheit, kein manueller Export |
| 2026-04-02 | Whitelist statt Blacklist für den Katalog | SKIP_SUFFIXES fragil bei neuen Modellen, Whitelist robuster (offen) |
| 2026-04-03 | DWR entfernt (v1.5) | rho=0.05, F1=0.20, misst Prosadichte statt Qualität |
| 2026-04-03 | Stats-Dashboard ohne Produktions-Tracking | Fortschritt, Seitenkomposition, DWR, VLM-Konfidenz und Konsensus entfernt, nur Qualitätsmetriken |
| 2026-04-03 | `_fill_missing_pages()` | Seiten-Bild-Desynchronisation behoben, 41 Objekte backfilled |
| 2026-04-03 | Page-JSON v0.2 mit descriptive_metadata | Dublin Core und materialtypologische Erweiterungen für Archivmetadaten |
| 2026-04-03 | Zwei Ausgabeformate | Page-JSON intern als Arbeitsformat, METS/MODS mit PAGE XML extern als Archiv- und Austauschformat |
| 2026-06-10 | Review-Modell mit drei Anzeige-Status | Agent-Prüfung bleibt von menschlicher Autorisierung unterscheidbar |
| 2026-08-21 | Proto-Edition-Manuskript bleibt Forschungsartefakt | Keine Einreichung; gepflegte Erkenntnisse liegen in [[editorial-methodology]], [[transcription-verification]] und [[architecture]] |
| 2026-10-28 | Wissensbasis nach Promptotyping-Vorlagen vereinheitlicht | Dateinamen signalisieren die Funktion; Herleitung in [[journal]] |
| 2026-12-25 | Eine Korrektur speichert nur den Text (Projektleitung) | Eine Freigabe ist eine ausdrückliche Aussage über das ganze Objekt |
| 2026-12-25 | Kein Manuskript im Repository (Projektleitung) | Das Repository enthält das Werkzeug; letzte Fassung in der Git-Historie, `feae6dc` |
| 2026-12-25 | Rückfragen als eigenes Feld `consult` | Eine offene Stelle und die Freigabe des übrigen Objekts bestehen nebeneinander |
| 2026-12-25 | Signale bleiben Stand der Maschinenfassung | Neu berechnete Signale würden die Modellausgabe nicht mehr beschreiben, gegen die sie kalibriert werden |
| 2026-12-25 | Kein voreingestelltes Transkriptionsmodell | Ein Lauf mit dem abgeschalteten Modell scheitert; die Modellwahl ist eine Entscheidung über Kosten und Qualität |
| 2026-12-25 | Review-Import aus Browser-Exporten und GT-Ansicht entfernt | Der Prüfserver speichert unmittelbar; beide Wege konnten Text und Status an der Konfliktprüfung vorbei schreiben |
| 2026-12-25 | Status und Hinweis als getrennte Filter (Projektleitung) | Eine gemeinsame Liste mischte, wer geprüft hat, mit dem, was noch zu tun ist |
| 2026-12-25 | Hilfe und Projektbeschreibung auf einer deutschen Seite (Projektleitung) | Die dargestellte README war lang, englisch und zum größten Teil Installationsanleitung |
