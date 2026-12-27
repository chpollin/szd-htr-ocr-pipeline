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
updated: 2026-12-27
language: de
authors: [Christopher Pollin]
type: plan
related:
  - "[[specification]]"
  - "[[journal]]"
  - "[[INDEX]]"
  - "[[transcription-guidelines]]"
---
# Plan

Die Projektleitung hat die Vorbereitung der ersten Vorabversion beauftragt. Die Veröffentlichung steht unter „Veröffentlichung und Anschlussprojekt“. Die [Übergabeliste vom 25. Dezember](../reports/uebergabe-2026-12-25.md) hält Beispiele und Empfehlungen zum damaligen Stand fest. Die Release-Entwürfe darin sind überholt. Entscheidungen stehen in [[specification]], abgeschlossene Arbeiten im [[journal]], die frühere Aufgabenliste in `d636e5c`.

## Zielbild

- Jedes Objekt des Bestands hat eine vollständige Transkription oder ist als unvollständig gekennzeichnet und für einen Neulauf vorgemerkt.
- Die Qualitätssignale sind gegen menschlich geprüfte Texte kalibriert, und die Editionsregeln decken die beim Review aufgetretenen Fälle ab.
- Die Exporte liegen für den freigegebenen Bestand vor, und ein GAMS-Reingest ist erprobt.
- Die Ergebnisse stehen als Eingabe für den Expert-in-the-Loop-Workflow von DIA-XAI bereit.

## 4a: Editionsregeln und Ground Truth

- [ ] Fünf Editionsregeln vom 2026-12-25 durch die Projekt-Reviewer:in bestätigen, nämlich Abbildungen und unlesbare Unterschriften, Text am Bildrand, Stempel und Randnotizen im Text, `[Marginalie: Text]` und Umstellungen ([[transcription-guidelines]] §3.5, §3.8, §3.9, §4.2, §4.5). Die Projektleitung hat sie entschieden, Prompts, Anzeige, CER und Export folgen ihnen.
- [ ] Bestand an die Regeln anpassen. Der Kataloghinweis „Klammern prüfen“ nennt die Seiten mit Beschreibungen des Modells. Jede Klammer wird am Bild geprüft, weil in manchen gedruckter Text steckt, geprüfte Objekte ändert nur ein Mensch. Fehlende Stempel und Randnotizen findet kein Hinweis.
- [ ] Leere Felder und Tabellen. Der Prompt der Gruppe E setzt „(leer)“, obwohl das nicht auf dem Blatt steht, der Prompt der Gruppe C verlangt „Feld: Wert“, das Protokoll trennt Spalten mit ` | ` ([[transcription-guidelines]] §4.3). Regel für leere Felder und eine gemeinsame Form entscheiden, vor einem Neulauf angleichen.
- [ ] Weitere Labels, etwa für Briefkopf und Adressseite, und Kompetenzgrundlage einer Freigabe ([[governance]] §5–6, [[review-findings]] B-08), dazu ein getrennter `source_check_status` ([[specification]], Review-Modell). Entscheidung bei der Projektleitung mit der Projekt-Reviewer:in.
- [ ] GT-Entwürfe zu 153, 137 und 194. Eine frühere Meldung nannte sie geprüft, die Dateien belegen das nicht ([[journal-archive]], 2026-12-12). Sie gelten als ungeprüft, bis jemand sie im Viewer bestätigt.
- [ ] Normalisierungsprofil, Aggregation und blind transkribierte Vergleichsmenge der CER ([[transcription-verification]], Entwurf). Die blinde Vergleichsmenge ruht, weil dafür niemand zur Verfügung steht (2026-12-17).

## 4b: Neulauf unvollständiger Transkriptionen

Zurückgestellt durch die Projektleitung am 2026-12-17. Der Code ist vorbereitet. Es fehlen drei Dinge, die nur die Projektleitung geben kann, nämlich die Modellwahl, ein gültiger Schlüssel und die Freigabe der Kosten.

- [ ] Umfang mit `python pipeline/transcribe.py --all --incomplete --dry-run` bestimmen. Ausgewählt werden Objekte mit ungelesenen Scans und mit unklarer Zuordnung von Text und Scan ([[evaluation-results]] §9.9). Geprüfte und korrigierte Objekte bleiben ausgenommen, sie sind am Bild zu korrigieren.
- [ ] Modell wählen. `gemini-3.1-flash-lite-preview` ist seit 2026-05-25 abgeschaltet. Vorgeschlagen ist `gemini-4-hydrogen` nach einem Test an den 20 Seiten des A/B/C-Experiments gegen `gemini-4-carbon`. Für historische Handschrift fehlt ein Beleg für beide. Dieselbe Entscheidung erledigt die offene Empfehlung des Experiments vom 2026-06-09, für Handschrift ein stärkeres Modell und ein Feld `uncertain_words` zu verwenden.
- [ ] Bild-Backup vorher ergänzen. Mehrere Objekte sind dort unvollständig, am stärksten `o_szd.939`, `o_szd.268` und `o_szd.267`. Die Liste steht in `reports/uebergabe-2026-12-25.md`.
- [ ] Nachzug erstmals transkribieren, nämlich `o:szd.3380`, `o:szd.3399` bis `3501` und die Lebensdokumente `o:szd.3515` bis `3527` (`reports/aal-ingest-restliste.md` §2.5). Sie fehlen im Katalog, und `--incomplete` zeigt sie ohne Bild-Backup nicht an. Ob sie zum Neulauf gehören, entscheidet die Projektleitung.
- [ ] Danach die Exporte und Viewer-Daten der neuen Ergebnisse erzeugen.

Agenten sind kein Ersatz, der Pilot verfehlte das Kriterium ([[evaluation-results]] §10).

## Qualitätssignale

- [ ] Schwellenwerte an menschlich geprüften Texten kalibrieren, einschließlich Precision und Recall von `language_mismatch`. Voraussetzung sind mehr bestätigte Objekte aus allen Gruppen.
- [ ] Flüssig umgedichtete Texte erkennen, die kein Signal auslöst (`o:szd.2745`, `o:szd.2759`). Möglich ist ein Vergleich zweier Modelle mit `verify.py`, beschränkt auf Fraktur-Drucke. Braucht Modell, Schlüssel und Freigabe wie 4b.

## Layout, Export und Austausch

- [ ] Layoutanalyse über den Bestand, nach Sichtprüfung der zweiten Welle ([[layout-analysis-architecture]]), dabei Sachfotos als eigenen Seitentyp erkennen. Braucht Bild-Backup und API-Zugang.
- [ ] GAMS-Reingest mit METS/MODS erproben. Zuständig sind GAMS und Projektleitung.
- [ ] Exporte für Objekte ohne Export (Briefkonvolute SZ-AAL, Bestände 99001 bis 99005). Vorher ist bei den Briefkonvoluten der Dokumenttyp im Export zu prüfen, der sonst `manuscript` statt Brief lautet.
- [ ] Rolle der Personen in der TEI-Ausgabe. Der Vertrag mit teiCrafter schreibt immer `contributor`, das Page-JSON unterscheidet Verfasser und Beteiligte. Beide Repositories zusammen ändern.
- [ ] TEI-Ausgabe gegen das offizielle RelaxNG-Schema validieren.
- [ ] Zuordnung der `correspDesc`-Einträge zu einzelnen Briefen.
- [ ] Im teiCrafter-Repository: JSON-Import, Sprachen und Epoche, Erweiterung des DTABf-Schemas, SZD-Vorlagen ([[teicrafter-integration]]).
- [ ] Sprachfeld der AAL-Objekte in GAMS und Cirilo klären, weil Cirilo pauschal „Deutsch“ setzt. Weitere Punkte in `reports/aal-ingest-restliste.md`.

## Veröffentlichung und Anschlussprojekt

- [ ] Die Projektleitung veröffentlicht den [geprüften Stand](../CHANGELOG.md) mit dem Tag `v0.1.0` auf GitHub als Vorabversion. Für eine DOI vorher die Zenodo-Anbindung des Repositorys prüfen, danach die Archivierung kontrollieren. Erst eine vergebene DOI in `CITATION.cff`, `codemeta.json` und README übernehmen.
- [ ] Ergebnisse als Eingabe für den Expert-in-the-Loop-Workflow von DIA-XAI ([[dia-xai-integration]]). Hängt am Pilotprojekt.

## Als Grenze dokumentiert

Diese früheren Aufgaben werden nicht weiter verfolgt, solange kein neuer Anlass besteht.

- Signale nach Korrekturen neu berechnen. Sie bleiben Stand der Maschinenfassung ([[specification]], Entscheidungslog).
- Gruppenspezifische Regeln auf der Projektseite. Sie zeigt die allgemeinen Regeln und verlinkt das vollständige Protokoll.
- Bildgröße vor dem API-Aufruf verringern. Bilder gehen unverändert an das Modell, die Bildzahl je Aufruf begrenzt `HTR_CHUNK_SIZE`.
- Text auf falscher Seite bei Typoskripten mit Rückseiten. Neue Läufe ordnen über den Bildnamen zu, der Bestand ist gekennzeichnet ([[evaluation-results]] §9.9).
- Kalibrierung der Verification-by-Vision. Das Verfahren ist durch die Agent-Verifikation abgelöst und ersetzt keine menschliche Prüfung.
- Wirksamkeit der Gruppen-Prompts ([[transcription-verification]] §3). Das Experiment ist nur zusammen mit einem Neulauf sinnvoll.
