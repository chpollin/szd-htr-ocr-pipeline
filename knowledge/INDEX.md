---
title: "Index"
aliases: [index, "MOC", "Map of Content", "Research Vault"]
project:
  name: "SZD OCR/HTR Pipeline"
  repository: "https://github.com/chpollin/szd-htr-ocr-pipeline"
method:
  name: "Promptotyping"
  url: "https://dhcraft.org/Promptotyping/"
template:
  name: "Vorlage Index"
  version: 0.4
  url: "https://dhcraft.org/Promptotyping/promptotyping-document/index"
  alias: "https://dhcraft.org/Promptotyping/#promptotyping-document-index"
status: active
language: de
version: 0.3
created: 2026-04-01
updated: 2026-12-27
authors: [Christopher Pollin]
related: [project, data, specification, architecture, governance, journal]
---

# Index

Einstieg in die Wissensbasis der SZD OCR/HTR Pipeline für einen Coding-Agenten zu Sessionbeginn, für Gutachtende, die eine Aussage gegen Code und Daten prüfen, und für die Projektleitung beim Wiedereinstieg. Die Tabellen unten ordnen jedes Dokument seiner Funktion nach der Konvention für Promptotyping Documents zu. Veränderliche Zahlen stehen in ihren Quellen, `docs/catalog.json`, `python pipeline/transcribe.py --all --dry-run` und `reports/`. Die Wissensbasis ist als Projektentscheidung auf Deutsch geschrieben, weil die Projektpartner auf Deutsch arbeiten.

## Dokumente

### Rahmen

| Pfad | Funktion | Routing Question | Aktualisierung |
|---|---|---|---|
| [[project]] | Charter | Was ist das Projekt, für wen, auf welcher Materialgrundlage, unter welcher Lizenz? | bei Änderung von Identität, Rollen oder Scope |
| [[specification]] | Specification | Was sollen Pipeline und Viewer tun, nach welchem Review-Modell, in welchen Ausgabeformaten, und welche Entscheidungen sind gefallen? | bei Anforderungs- oder Entscheidungsänderung |
| [[governance]] | Governance | Wer darf welchen Status setzen und welche Entscheidung treffen, und welche Kompetenz trägt eine Freigabe? | bei Änderung von Rollen oder Befugnissen |

### Material und Fachregeln

| Pfad | Funktion | Routing Question | Aktualisierung |
|---|---|---|---|
| [[data]] | Material | Woraus besteht der Korpus, Sammlungen, Prompt-Gruppen, Sprachen, Hände, Bildmengen? | bei neuer Lieferung oder Backup-Änderung |
| [[transcription-guidelines]] | Domain Knowledge | Nach welchen Regeln wird diplomatisch transkribiert, welches Markup gilt? | bei editorischer Entscheidung |
| [[editorial-methodology]] | Domain Knowledge | Wie hängen editorischer Status, Betriebskontexte, Provenienz und Modellabhängigkeit zusammen? | bei Änderung des Statusmodells oder der Quellenhierarchie |

### Architektur

| Pfad | Funktion | Routing Question | Aktualisierung |
|---|---|---|---|
| [[architecture]] | Architecture | Wie fließen Daten durch die Pipeline, welche Komponenten, Modelle und Archivformate gibt es, welches Bedrohungsmodell gilt? | bei Architekturänderung |
| [[page-json-architecture]] | Architecture | Wie führt Page-JSON v0.2 Text, Layout und deskriptive Metadaten zusammen? | bei Schemaänderung |
| [[layout-analysis-architecture]] | Architecture | Wie arbeitet die Regionenerkennung und wie wird nach PAGE XML exportiert? | bei Änderung der Layout-Stufe |

### Prüfung

| Pfad | Funktion | Routing Question | Aktualisierung |
|---|---|---|---|
| [[transcription-verification]] | Verification | Mit welchen Verfahren, Signalen und Maßen prüfen wir Transkriptionen? | bei Änderung eines Verfahrens oder Signals |
| [[evaluation-results]] | Verification | Wie gut sind die Transkriptionen, welche Fehler treten auf, und wie weit reicht die CER? | bei neuer Messung oder neuem Fehlertyp |
| [[tei-working-edition]] | Verification | Wie entsteht und wie prüft man die isolierte TEI-Arbeitsfassung mit Textzeugen, Bildfolgen und Registerlinks? | bei neuer Kandidatenfassung |
| [[review-findings]] | Quality Assurance | Welche Befunde und Vorschläge kommen aus dem laufenden Review, mit welcher Urheberschaft? | bei jedem neuen Befund oder Statuswechsel |

### Schnittstellen

| Pfad | Funktion | Routing Question | Aktualisierung |
|---|---|---|---|
| [[teicrafter-integration]] | Integration | Wie wird Page-JSON deterministisch zu teiCrafter-ladbarem TEI mit Marker-Anreicherung? | bei Änderung des Konverters oder der teiCrafter-Seite |
| [[converter-reference]] | Reference | Welche Regel bildet welches Feld der Page-JSON auf welches TEI-Element ab (englischer Vertrag, aus teiCrafter übernommen)? | bei Änderung der Abbildung |
| [[dia-xai-integration]] | Integration | In welchem Verhältnis steht die Pipeline zum DIA-XAI-Pilotprojekt und zum Verifikationsantrag? | bei Änderung des Antrags- oder Pilotstands |

### Prozess

| Pfad | Funktion | Routing Question | Aktualisierung |
|---|---|---|---|
| [[plan]] | Planning | Welche Arbeit ist angenommen, in welcher Phase, und welche Entscheidungen stehen aus? | bei Abschluss oder Aufnahme einer Aufgabe |
| [[journal]] | Provenance und Offenes | Was ist offen, und welche Übergänge wurden integriert, verworfen oder korrigiert, und warum? | zum Sessionstart und nach jedem sachlich zusammengehörigen Übergang |
| [[journal-archive]] | Provenance | Wie lautet ein verdichteter Journaleintrag im vollen Wortlaut? | nur bei einer Verdichtung des Journals |

`review-findings.md` ist eine Spezialisierung nach dem Muster `<subject>-<function>.md` für Quality Assurance. Sie trägt Material vor der Entscheidung, das die Projekt-Reviewer:in am Faksimile und am Viewer beobachtet. Zwei Eigenschaften rechtfertigen das eigene Dokument. Jeder Befund trägt eine stabile ID (`B-01`, `B-02`, …), auf die Journal, Issues und Commits verweisen, und jeder Absatz ist nach Urheberschaft mit **[J]** oder **[C]** gekennzeichnet. Ein allgemeines Testing-Dokument hätte für diese Kennzeichnung und für die Regel, dass **[J]**-Absätze unverändert bleiben, keinen Ort.

### Frühere Dateinamen

Die Wissensbasis wurde am 2026-10-28 nach den Promptotyping-Vorlagen vereinheitlicht. **[J]**-Absätze verwenden die früheren Namen, ebenso das Journal vor seiner ersten Verdichtung (`3d7f216`); `aliases:` im Frontmatter führen sie auf das aktuelle Dokument.

| Früherer Name | Aktuelles Dokument |
|---|---|
| `index.md` | `INDEX.md` |
| `data-overview.md` | `data.md` |
| `annotation-protocol.md` | `transcription-guidelines.md` |
| `editorial-model.md` | `editorial-methodology.md` |
| `verification-concept.md` | `transcription-verification.md` |
| `evaluation-results.md` (bis 2026-10-28) | seit 2026-12-17 wieder eigenes Dokument, Messbericht `reports/cer-baseline-report-2026-04-02.md` |
| `expert-in-the-loop.md` | `governance.md` |
| `htr-interchange-format.md` | `page-json-architecture.md` |
| `layout-analysis.md` | `layout-analysis-architecture.md` |
| `page-xml-mets-architecture.md` | `architecture.md`, Abschnitt Archivformat |
| `security.md` | `architecture.md`, Abschnitt Sicherheit, Befunde in `reports/security-review-2026-04-02.md` |
| `stats-dashboard.md` | `specification.md`, Abschnitt Statistikseite (entfernt) |
| `verification-fair4rs.md` | `reports/fair4rs-verification-2026-07-23.md`, offene Maßnahmen in `plan.md` |

## Ablagezonen

- `knowledge/` enthält die dauerhaft gepflegten Promptotyping Documents einschließlich des Journals mit dem Abschnitt `## Open`.
- `reports/` ist die Ablagezone für datierte Berichte, Audits und Befundlisten, die nicht fortgeschrieben werden. Sie entspricht der Zone `snapshots/` der Konvention; der Name ist im Repository etabliert und wird von Skripten beschrieben. Messwerte und Stichtagsbefunde liegen hier, ihre gültige Deutung in `knowledge/`.
- `data/` hält die TEI-Metadaten als übernommenes Quellmaterial; die Faksimiles liegen im lokalen Backup außerhalb des Repositorys.
- `results/`, `docs/catalog.json` und `docs/data/` sind von der Pipeline erzeugte Artefakte; `results/README.md` beschreibt ihren Aufbau.

## Lesepfade

- Sessionstart: [[INDEX]] → [[journal]] (`## Open`) → [[plan]] → aufgabenrelevantes Dokument, wie in `CLAUDE.md`. Beim ersten Einstieg zusätzlich [[project]].
- Ergebnisdatei verstehen: [[specification]] (Ausgabeformate) → [[page-json-architecture]] → `results/README.md`.
- Prüfstatus und Provenienz prüfen: [[governance]] → [[transcription-verification]] → `README.md` (Trust tiers) → `pipeline/serve.py`.
- Archivexport nachvollziehen: [[architecture]] → [[page-json-architecture]] → [[teicrafter-integration]].
- Editorischen Rahmen verstehen: [[editorial-methodology]] → [[transcription-guidelines]] → [[transcription-verification]].
- Entstehung nachvollziehen: `README.md` (How this was built) → [[journal]] → [[review-findings]].

## Konvention

Die Wissensbasis folgt der Konvention für Promptotyping Documents (https://dhcraft.org/Promptotyping/), die Naming Contract, Frontmatter-Schema, Routing-Heuristik und Strukturprinzipien regelt. Jedes Dokument trägt den Pflichtkern `title`, `project`, `method`, `status`, `created`, `updated`; wo eine Katalogvorlage existiert, bindet `template:` das Dokument an sie. Die gemeinsame Schemaversion steht nur hier im Feld `version:` und gilt für alle Dokumente dieses Ordners; sie steigt, wenn sich Pflichtfelder oder Funktionen ändern. Das Feld `generated-with` steht nur, wo die Git-Historie ein einziges Modell über die gesamte Dateigeschichte ausweist. Der Viewer bindet die Wissensbasis seit dem 2026-12-17 nicht mehr ein und verlinkt sie auf GitHub.

Design hat kein eigenes Dokument; das Designsystem liegt in `docs/app.css`, die Ansichten beschreibt [[specification]]. Die Teststrategie steht im Action-Layer `CLAUDE.md`, die Prüfungen selbst unter `tests/` und `pipeline/test_*.py`. Eine Technology Baseline entfällt, weil das Repository keine Artefaktfamilie mit anderen Projekten teilt.

## Begriffe

### [J] und [C]

Urheberschaftsmarker je Absatz. **[J]** kennzeichnet eine fachliche Beobachtung der Projekt-Reviewer:in (Universität Salzburg), **[C]** eine maschinelle Nachprüfung durch einen Agenten mit angegebenem Kommando.

Verwendet in [[review-findings]], [[governance]].

### Agent-Verifikation

Bild-Text-Vergleich eines Objekts durch einen Vision-Agenten, der Fehler korrigiert und den Status `agent_verified` mit Modellkennung schreibt. Sie erhöht die Evidenz, ersetzt die menschliche Prüfung aber nicht.

Verwendet in [[transcription-verification]], [[specification]].

### CER

Zeichenfehlerrate (Character Error Rate). Die Berichte teilen die über alle Seiten summierte Levenshtein-Distanz durch die Zeichenzahl der normalisierten Referenz. Das Verfahren steht in [[transcription-verification]], die Referenzbestände in [[evaluation-results]].

Verwendet in [[transcription-verification]], [[editorial-methodology]].

### needs_review

Triage-Kennzeichen, im Viewer der Hinweis „Mit Qualitätssignal", gesetzt aus den aktiven Qualitätssignalen. Es ist kein Prüfstatus.

Verwendet in [[specification]], [[transcription-verification]].

### Page-JSON

Internes Arbeitsformat je Objekt mit Text, optionalen Koordinaten und deskriptiven Metadaten, Schema `schemas/page-json-v0.2.json`.

Verwendet in [[page-json-architecture]], [[architecture]].

### Prompt-Gruppe

Einer von neun Dokumenttypen A–I (Handschrift bis Korrespondenz), der den Gruppen-Prompt bestimmt und automatisch aus den TEI-Metadaten zugeordnet wird.

Verwendet in [[data]], [[architecture]].

### quality_signals

Regelbasierte Textstatistik je Objekt, nach der Transkription ohne weiteren API-Call berechnet. Sie priorisiert Review-Aufwand und misst keine Korrektheit.

Verwendet in [[transcription-verification]], [[specification]].

### SZ-AAL

Signaturgruppe der Briefkonvolute, im Repository als Sammlung `autographen` geführt und immer Prompt-Gruppe I zugeordnet.

Verwendet in [[data]].

## Außerhalb von knowledge/

- [CHANGELOG.md](../CHANGELOG.md) dokumentiert Prüfstand und Grenzen der Software. Die [GitHub-Releases](https://github.com/chpollin/szd-htr-ocr-pipeline/releases) belegen, welche Versionen erschienen sind.
- [CLAUDE.md](../CLAUDE.md), Action-Layer für Agenten
- [README.md, Abschnitt How this was built](../README.md#how-this-was-built), Methode, beteiligte Modelle, Verifikationsschichten und bekannte Grenzen für Lesende von außen
- [results/README.md](../results/README.md), Aufbau der Ergebnisdateien
