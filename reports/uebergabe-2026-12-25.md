# Übergabeliste, 25. Dezember 2026

Was nach dem Abschluss des Werkzeugs offen bleibt, getrennt nach Zuständigkeit. Zahlen gelten für diesen Tag. Nichts davon verhindert das Prüfen, Korrigieren, Freigeben oder Exportieren.

## Projektleitung

1. Neulauf. 108 Objekte haben ungelesene Scans oder eine unklare Zuordnung von Text und Scan, zusammen 1.784 als ungelesen vermerkte Scans, davon 1.315 Handschrift. Dazu kommen 694 Scans, die im Bild-Backup und deshalb auch in den Ergebnissen fehlen (unten, die zwei von `o_szd.351` sind schon als ungelesen gezählt). Es fehlen Modellwahl, gültiger Schlüssel und Freigabe der Kosten. Ein Neulauf liest jedes Objekt ganz. Bei höchstens 20 Bildern je Aufruf sind das rund 340 Aufrufe ohne und rund 370 mit den fehlenden Scans, Wiederholungen nicht gerechnet. Die frühere Schätzung von rund 260 war zu niedrig. Die Zahl der ungelesenen Scans enthält auch leere Rückseiten und Seiten, die im Dezember nachgelesen, aber nicht übernommen wurden. `o:szd.2745` ist nicht darunter, weil sein flüssig umgedichteter Text kein Signal auslöst. Wer es neu lesen will, nennt es einzeln mit `--force`. Ablauf unten.
2. Tag, Release und Zenodo. Vorbereitet unten.
3. Issue 1 kommentieren und offen lassen, Issue 2 kommentieren und schließen. Texte unten.
4. Rechte an den Briefkonvoluten SZ-AAL und den Beständen 99001 bis 99005 mit dem Archiv klären. Bis dahin gibt es für sie keine Exporte. Bei `o:szd.263` und `o:szd.947` nennt das METS CC BY nur aus einem früheren Vorgabewert, eine Quelle dafür fehlt.
5. Label-Vokabular und Kompetenzgrundlage einer Freigabe gemeinsam mit der Projekt-Reviewer:in festlegen (`knowledge/governance.md` §5 und 6).

6. Die TEI-Ausgabe nennt jede Person `contributor`, auch wo das Page-JSON `author` angibt (`o:szd.72`, `o:szd.1079`, `o:szd.2215`). Das folgt dem gemeinsamen Vertrag mit teiCrafter (`knowledge/converter-reference.md`) und wäre dort und hier zusammen zu ändern.

## Projekt-Reviewer:in (Universität Salzburg)

### Am Bild zu prüfen

- `o:szd.2213` und `o:szd.2217` sind freigegeben, `o:szd.2264` und `o:szd.2322` agentisch geprüft. Bei allen vier ist unklar, ob jeder Text beim richtigen Scan steht. Ein Neulauf fasst sie nicht an. Bitte Seite für Seite vergleichen und gegebenenfalls korrigieren.
- `o:szd.2215`. Die handschriftlichen Zusätze auf Seite 1 sind offen. Sie lassen sich jetzt mit „Rückfrage“ markieren.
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

1. In den Einstellungen von Zenodo das Repository für die GitHub-Anbindung freischalten. Erst danach den Release anlegen, sonst entsteht keine DOI.
2. Auf GitHub einen Release mit dem Tag `v1.0.0` auf `main` anlegen, Titel „SZD-HTR 1.0.0“, Text:

   > First complete release of the review tool, viewer, transcription pipeline and exports for the Stefan Zweig estate. Transcriptions are machine output with a recorded checking status per object. Known limits are listed in the README.

3. Die DOI in `CITATION.cff` (`doi:`), `codemeta.json` (`identifier`) und in der README eintragen, `version: 1.0.0` ergänzen.
