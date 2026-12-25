# Übergabeliste, 25. Dezember 2026

Was nach dem Abschluss des Werkzeugs offen bleibt, getrennt nach Zuständigkeit. Zahlen gelten für diesen Tag. Nichts davon verhindert das Prüfen, Korrigieren, Freigeben oder Exportieren.

## Projektleitung

1. Neulauf. 108 Objekte haben ungelesene Scans oder eine unklare Zuordnung von Text und Scan, zusammen 1.784 als ungelesen vermerkte Scans, davon 1.315 Handschrift. Dazu kommen 694 Scans, die im Bild-Backup und deshalb auch in den Ergebnissen fehlen (unten, die zwei von `o_szd.351` sind schon als ungelesen gezählt). Es fehlen Modellwahl, gültiger Schlüssel und Freigabe der Kosten. Ein Neulauf liest jedes Objekt ganz. Bei höchstens 20 Bildern je Aufruf sind das rund 340 Aufrufe ohne und rund 370 mit den fehlenden Scans, Wiederholungen nicht gerechnet. Die frühere Schätzung von rund 260 war zu niedrig. Die Zahl der ungelesenen Scans enthält auch leere Rückseiten und Seiten, die im Dezember nachgelesen, aber nicht übernommen wurden. `o:szd.2745` ist nicht darunter, weil sein flüssig umgedichteter Text kein Signal auslöst. Wer es neu lesen will, nennt es einzeln mit `--force`. Ablauf unten.
2. Tag, Release und Zenodo. Vorbereitet unten.
3. Issue 1 kommentieren und offen lassen, Issue 2 kommentieren und schließen. Texte unten.
4. Erledigt. Alle Transkriptionen stehen unter CC BY 4.0 (Entscheidung der Projektleitung, 2026-12-25). Exporte der Briefkonvolute SZ-AAL und der Bestände 99001 bis 99005 fehlen noch. 99001 bis 99005 sind Dubletten von 3020, 3132, 3144, 3155 und 3166 und im Katalog so gekennzeichnet. Bei `o:szd.263` und `o:szd.947` nennt GAMS keinen Rechteinhaber. Die Exporte geben die Angabe von GAMS wieder und nennen deshalb dort keinen, die Lizenz des Textes ist davon unberührt.
5. Label-Vokabular und Kompetenzgrundlage einer Freigabe gemeinsam mit der Projekt-Reviewer:in festlegen (`knowledge/governance.md` §5 und 6).

6. Die TEI-Ausgabe nennt jede Person `contributor`, auch wo das Page-JSON `author` angibt (`o:szd.72`, `o:szd.1079`, `o:szd.2215`). Das folgt dem gemeinsamen Vertrag mit teiCrafter (`knowledge/converter-reference.md`) und wäre dort und hier zusammen zu ändern.

## Projekt-Reviewer:in (Universität Salzburg)

### Am Bild zu prüfen

- `o:szd.2213` und `o:szd.2217` sind freigegeben, `o:szd.2264` und `o:szd.2322` agentisch geprüft. Bei allen vier ist unklar, ob jeder Text beim richtigen Scan steht. Ein Neulauf fasst sie nicht an. Bitte Seite für Seite vergleichen und gegebenenfalls korrigieren.
- `o:szd.2215`. Die handschriftlichen Zusätze auf Seite 1 sind offen. Sie lassen sich jetzt mit „Rückfrage“ markieren.
- `o:szd.1270`, Scan 2. Freigegeben ist „{en} Touraine“, zwei agentische Bildlesungen lasen „notamment à Toscanini“. Bei `o:szd.1083` und `o:szd.2846`, jeweils Seite 1, sind ebenfalls Lesefehler im freigegebenen Text zu vermuten (`knowledge/evaluation-results.md` §9.11).
- Volpone-Notiz `o:szd.1475`. Gehört „10340“ zur Zeile „Okt 37“, und wie ist das Währungszeichen zu lesen (Bild 1)?

### Drei editorische Entscheidungen

Bis zur Entscheidung gilt die Übergangsregel in `knowledge/transcription-guidelines.md` §8 Nr. 5 bis 7. Die Empfehlungen sind Vorschläge eines Agenten.

**Abbildungen.** Das Modell beschreibt Bilder in selbst erfundenen Klammern. Beispiel `o:szd.2538`, Seite 3:

```text
[Abbildung: The Slum von James Pryde]
The Slum James Pryde
```

Die erste Zeile steht nicht auf dem Blatt, die zweite ist die gedruckte Bildunterschrift. In `o:szd.2286`, Seite 3, steht die gedruckte Unterschrift dagegen in der Klammer (`[Bildunterschrift: Albert Welti - Züricher Legende]`), wer sie löscht, löscht Quellentext.

Empfehlung: Im Text steht nur `[Abbildung]` auf einer eigenen Zeile, die Bildunterschrift folgt als normaler Text, eine Beschreibung gehört in die Notiz der Seite. So bleibt die Transkription frei von Text, der nicht auf dem Blatt steht. Dasselbe Muster würde für `[Unterschrift]` gelten, wo eine Unterschrift nicht lesbar ist, sonst wird sie transkribiert.

**Text am Bildrand.** Bei Detailaufnahmen ergänzt das Modell abgeschnittene Wörter aus anderen Aufnahmen. Beispiel `o:szd.1056`, Seite 2: Auf dem Bild steht `Uebertr.a.Kto.Oesterrei`, in der Transkription `Uebertr. a. Kto. Oesterreich`.

Empfehlung: Je Scan nur das Sichtbare, das angeschnittene Wort mit `[...]`, also `Oesterrei[...]`. Der vollständige Text steht auf der Gesamtaufnahme. Bestehende Ergänzungen werden erst beim Gegenlesen geändert.

**Umstellungen.** Auf Korrekturfahnen sind Wortgruppen eingekreist und mit einer Linie versetzt. Beispiel `o:szd.2759`, Seite 1: „alles und das Wichtigste“ gehört hinter „Unterschrift,“, das Modell setzt nur eine öffnende Klammer.

Empfehlung: Die Übergangsregel dauerhaft übernehmen, also `~~alles und das Wichtigste~~` am alten und `{alles und das Wichtigste,}` am neuen Ort mit der Notiz „Umstellung durch Korrekturzeichen“. Das kommt ohne neues Zeichen aus. Randzeichen des Setzers (`L`, `/ e`) werden nicht transkribiert, ihre Wirkung im Text aber wiedergegeben.

Mit derselben Entscheidung zu klären ist, ob Stempel und Randnotizen im Text stehen, wie das Annotationsprotokoll verlangt, oder in den Notizen, wohin sie die Prompts der Gruppen C, H und I schicken. Empfehlung: im Text, nach dem Protokoll.

## GAMS und Archiv

- Katalogbeziehung zwischen `o:szd.1338` und `o:szd.1475`, deren drei Bilder paarweise gleich sind.
- Verweise auf den Aufbewahrungsort bei `o:szd.878`, `o:szd.883` und `o:szd.1757`, und die Zuordnung von SZDAUT.
- Sprachfeld der SZ-AAL-Objekte, in dem Cirilo pauschal „Deutsch“ setzt, und die übrigen Punkte in `reports/aal-ingest-restliste.md`.
- 51 Korrespondenzen ohne Signaturfeld im METS von GAMS, bei `o:szd.996` steht die Signatur im Titel.
- Fehlende Scans im Bild-Backup nach Metadaten und Ergebnisdateien: `o_szd.939` (99 von 427 vorhanden), `o_szd.268` (91 von 321), `o_szd.267` (107 von 232), `o_szd.231` (189 von 195), `o_szd.351` (232 von 234), je einer bei `o_szd.227`, `o_szd.315`, `o_szd.2574`, `o_szd.2743` und `o_szd.2934`. Zu prüfen ist, ob GAMS sie ausliefert.
- Lizenz. Die METS von GAMS nennen als Rechteinhaber „Literaturarchiv Salzburg, https://stefanzweig.digital, CC-BY“, die vier Katalogdateien von Stefan Zweig Digital stehen dagegen unter CC BY-NC 4.0. Dieselbe CC-BY-Angabe steht in GAMS auch bei Briefkonvoluten SZ-AAL (geprüft an `o:szd.3020`, `o:szd.3120` und `o:szd.3132`). Die Transkriptionen stehen unter CC BY 4.0. Zu klären ist nur, ob die Angabe CC BY-NC in den Katalogdateien noch gilt.
- Probelauf für den Reingest der METS/MODS-Dateien.

## Ablauf des Neulaufs

1. In `.env` `GOOGLE_API_KEY`, `HTR_MODEL` und `SZD_BACKUP_ROOT` setzen, `pip install -r requirements-transcription.txt`.
2. `python pipeline/transcribe.py --all --incomplete --dry-run` zeigt die Objekte.
3. Ein Objekt zur Probe, zum Beispiel `python pipeline/transcribe.py o_szd.2491 -c aufsatzablage --incomplete`, Text am Bild vergleichen und die Kosten beim Anbieter ablesen.
4. Nach Freigabe `python pipeline/transcribe.py --all --incomplete`. Abgebrochene Läufe lassen sich mit demselben Befehl fortsetzen. Scans, die im Bild-Backup fehlen, lösen keinen weiteren Lauf aus, bis sie dort liegen.
5. Den Modellnamen in `STORED_MODELS` in `pipeline/config.py` vorn eintragen, `python pipeline/publish.py` ausführen, testen.

## Kommentar zu Issue 1

> Stand der Befunde nach der Überarbeitung vom 25. Dezember 2026. Die vollständige Sammlung mit den Befunden 3 bis 8 steht in [reports/issue-review-fehlersammlung.md](https://github.com/chpollin/szd-htr-ocr-pipeline/blob/main/reports/issue-review-fehlersammlung.md).
>
> Behoben: Objekte ohne Text zeigen ihr Faksimile und lassen sich nicht freigeben (1). Zeichensalat ist repariert und wird von einem Test erkannt (7). Eine Speicherung aus einer veralteten Ansicht wird abgelehnt, der eigene Text bleibt erhalten (8).
>
> Als Grenze dokumentiert: Flüssig umgedichteter Text löst kein Signal aus (4). Verlässlich findet ihn nur das Gegenlesen am Bild.
>
> Zur editorischen Entscheidung vorbereitet, mit Beispielen und Empfehlung in [reports/uebergabe-2026-12-25.md](https://github.com/chpollin/szd-htr-ocr-pipeline/blob/main/reports/uebergabe-2026-12-25.md): Abbildungen (2), Text am Bildrand (3), Stempel und Randnotizen (5), Umstellungen (6).

Empfehlung: kommentieren und offen lassen, bis die editorischen Entscheidungen gefallen sind.

## Kommentar zu Issue 2

> Umgesetzt. Neben „Bearbeiten“ steht im lokalen Prüfwerkzeug „Rückfrage“. Eine Rückfrage gehört zu einer Seite und besteht neben dem Prüfstatus, ein freigegebenes Objekt kann also eine offene Stelle haben. Der Katalog hat den Filter „Rückfrage offen“, auch auf der öffentlichen Seite. Wer die Stelle gelesen hat, trägt die Lesung ein und schließt die Rückfrage mit einer kurzen Antwort, die erhalten bleibt.

Empfehlung: kommentieren und schließen.

## Tag, Release und Zenodo

Vorgesehen ist 0.1.0 als Vorabversion mit dem Prüfstand `built`. Eine 1.0 setzt voraus, dass eine fachkundige Person den Stand für einen benannten Zweck angenommen hat und Datenformate und Adressen stabil bleiben. Beides fehlt. Hat vor dem Release ein unabhängiger Agent den ganzen Stand geprüft und keinen wesentlichen Befund mehr, lautet der Prüfstand `reviewed`.

Die Nummer steht noch in keiner anderen Datei, weil eine öffentliche Nummer ihre Marke braucht.

1. In den Einstellungen von Zenodo das Repository für die GitHub-Anbindung freischalten, falls eine DOI gewünscht ist. Das geschieht vor dem Release. Ob Zenodo auch Vorabversionen archiviert, ist nicht geprüft.
2. Ein Agent überträgt die Entwürfe unten in die Dateien, setzt das Datum des Releases ein und committet `Release 0.1.0`.
3. Auf GitHub aus diesem Commit einen Release mit dem Tag `v0.1.0` anlegen, „Set as a pre-release“ ankreuzen, Titel „SZD-HTR 0.1.0 (pre-release)“, Text:

   > Pre-release of a research prototype for transcribing and reviewing the Stefan Zweig estate, with viewer, local review tool, transcription pipeline and exports. Verification state: built. The automated tests pass, and no domain expert has accepted this version for a purpose.
   >
   > Most transcriptions are unreviewed machine output. The viewer shows the checking status of every object. Data formats and addresses may still change. All transcriptions are licensed under CC BY 4.0. The README lists the known limits.

4. Liegt eine DOI vor, kommt sie in `CITATION.cff` (`doi:`), `codemeta.json` (`identifier`) und die README.

### Entwurf für CHANGELOG.md

```markdown
# Changelog

Version numbers follow Semantic Versioning. Below 1.0 everything may change. The word beside the number states who has checked the version: built (tests pass), reviewed (an independent agent found nothing substantial) or validated (a domain expert accepted it for a named purpose).

## 0.1.0, built, YYYY-MM-DD

First numbered version.

- Viewer and catalogue with facsimile, transcription and checking status of every object.
- Local review tool to correct, approve and query transcriptions.
- Transcription pipeline with nine prompt groups and rule-based quality signals.
- Exports to Page-JSON v0.2, METS/MODS, PAGE XML and TEI.

Checked: the automated tests in `tests/` and `pipeline/`.

Not checked: most transcriptions. The share a human has confirmed follows from the review status in `docs/catalog.json`. No domain expert has accepted the version.

Known gaps: objects with unread scans or unclear page assignment, no exports for the letter convolutes SZ-AAL, three open editorial decisions, no trial import of the METS files into GAMS.
```

### Entwurf der Metadaten

`CITATION.cff`, zwei Zeilen ergänzen:

```yaml
version: 0.1.0
date-released: YYYY-MM-DD
```

`codemeta.json`, zwei Felder ergänzen und `dateModified` auf dasselbe Datum setzen:

```json
"version": "0.1.0",
"developmentStatus": "wip"
```

README, eine Zeile vor dem Satz zu den Zitierangaben:

```markdown
Current version: 0.1.0 (pre-release, built), see [`CHANGELOG.md`](CHANGELOG.md).
```
