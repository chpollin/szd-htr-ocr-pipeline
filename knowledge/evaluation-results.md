---
title: "Prüfergebnisse"
aliases: ["Prüfergebnisse", "CER-Baseline", "Fehlertypologie"]
project:
  name: "SZD OCR/HTR Pipeline"
  repository: "https://github.com/chpollin/szd-htr-ocr-pipeline"
method:
  name: "Promptotyping"
  url: "https://dhcraft.org/Promptotyping/"
template:
  name: "Vorlage Verification"
  version: 0.1
  url: "https://dhcraft.org/Promptotyping/promptotyping-document/verification"
  alias: "https://dhcraft.org/Promptotyping/#promptotyping-document-verification"
status: active
created: 2026-12-17
updated: 2026-12-25
authors: [Christopher Pollin]
type: concept
related:
  - "[[transcription-verification]]"
  - "[[governance]]"
  - "[[data]]"
---

# Prüfergebnisse der SZD-HTR-Pipeline

Gemessene und beobachtete Ergebnisse zur Transkriptionsqualität, nämlich die Reichweite der menschlichen Prüfungen mit der CER, die Fehlertypologie (§9) und der Pilot zur Agententranskription (§10). Die Verfahren beschreibt [[transcription-verification]]. Verweise auf §1 bis §8 meinen dieses Dokument.

## Reichweite der menschlichen Prüfungen

Stand 2026-12-17, ausgezählt an `results/` mit `evaluate.normalize_text` und der Korrekturquelle je Seite aus `edit_history.source`.

Die Projekt-Reviewer:in hat 42 Objekte am Faksimile geprüft und freigegeben, nämlich 24 Korrespondenzen, 13 Stücke der Aufsatzablage, drei Briefe aus SZ-AAL und zwei Werkstücke. Auf 48 von 178 Textseiten weicht die heutige Fassung von der Modellfassung ab. Von diesen Seiten gehen 37 auf menschliche, 5 auf agentische und 6 auf gemischte Korrekturen zurück.

| Teilmenge | Änderungsrate | Einordnung |
|---|---|---|
| alle 42 Objekte | 0,60 % | Die Hälfte der Zeichen stammt aus drei unverändert freigegebenen Drucken (2434, 2538, 2639) |
| Zweigs handschriftliche Briefe an Masereel (1639, 1641, 1642, 1643, 1648, 1649) | 3,8 % | Ohne die drei nachgetragenen Sammlerstempel 2,3 %. Der Rest enthält auch einen ergänzten Briefkopf |
| Zweigs Briefe an Lotte Altmann (3255, 3256) | 1,0 % | Korrigierte Lesungen, einzelne Stellen mit `[?]` offen |
| Briefe Rollands an Zweig (1268, 1269, 1270) | 1,0 % | Fast vollständig ein ergänzter Poststempel |

Für Zweigs Handschrift liegen damit acht von der Projekt-Reviewer:in geprüfte Briefe vor. Die CER der Modellfassung gegen ihren geprüften Text beträgt 2,6 %, ohne die drei nachgetragenen Sammlerstempel 1,7 %. Das ist eine CER gegen eine menschlich korrigierte Referenz. Sie ist vermutlich eine Untergrenze, denn die Prüfende hatte die Modellfassung vor sich, die Auswahl folgt editorischen Prioritäten, und übersehene Lesefehler zählen als richtig. Die Rate vermischt außerdem Lesefehler mit Auslassungen wie Stempeln und Briefköpfen. Die Prompt-Gruppe bezeichnet auch nicht verlässlich die Schrift, denn die drei genannten Drucke stehen in der Gruppe `handschrift`.

Bei Zweigs Handschrift liegt eine weitere Grenze. Die Projekt-Reviewer:in hält im [Issue zur Expertenrückfrage](https://github.com/chpollin/szd-htr-ocr-pipeline/issues/2) fest, dass sie einzelne Passagen schwer oder gar nicht lesen kann, und nennt zwei Personen für Rückfragen. Das betrifft einzelne Stellen und stellt ihre übrigen Prüfungen nicht in Frage. Bei `o:szd.2215` ist der Druck freigegeben, während handschriftliche Zusätze offen sind. Der Objektstatus zeigt das nicht an. Seit dem 2026-12-25 lassen sich solche Stellen als Rückfrage markieren ([[specification]]).

Eine zusätzliche blinde Vergleichstranskription wurde am 2026-12-17 erwogen und verworfen, weil dafür niemand zur Verfügung steht. Berichtet wird die CER gegen die menschlich korrigierte Referenz, mit Umfang, Auswahl und dem Hinweis, dass die Prüfung an der Modellfassung erfolgte.

### Herkunft der früher genannten Korpus-CER

Das im Juli 2026 verfasste Manuskript nannte eine Korpus-CER von 0,962 Prozent (56 Seiten, 40 Objekte) als Rate gegen menschliche Korrekturen. Diese Bezeichnung ist falsch. Ein Audit vom 2026-10-30 ergab, dass alle 56 Seiten auf agentischen Korrekturen beruhen und das Skript die Korrekturquellen damals nicht trennte. Der Neulauf vom selben Tag ergab 0,948 Prozent für agentisch korrigierte Seiten (56 Seiten, 40 Objekte) und 11,875 Prozent für menschlich korrigierte Seiten (34 Seiten, 23 Objekte). 27 menschlich geprüfte Objekte ohne gespeicherte Änderungen lagen außerhalb dieser Auswertung. Die beiden Raten umfassen verschiedene Seiten, und beide zählen nur Seiten mit Korrekturen. Sie messen daher weder denselben Bestand noch die Erkennungsleistung des Modells. Der heutige Stand mit getrennten Quellen steht in `reports/cer-from-edits.md`, die Rate über alle menschlich geprüften Seiten im vorigen Abschnitt.

Nicht dokumentiert sind Gesamtzahl der Token, Kosten und Dauer des Produktionslaufs. Die Ergebnisdateien enthalten diese Angaben nicht.

## 9. Fehlertypologie

Erhoben in der CER-Baseline vom 2. April 2026 (`reports/cer-baseline-report-2026-04-02.md`, dort §4) an verifizierten Objekten aller neun Prompt-Gruppen. Die Typen gelten weiter als Prüfraster für Review und Agent-Verifikation; Häufigkeiten beziehen sich auf jene Stichprobe.

### 9.1 Fraktur-spezifische Fehler (Schweregrad: hoch)

| Fehler | Transkription | Korrekt | Objekt |
|---|---|---|---|
| Langes s → f | selbst**f**eligen | selbst**s**eligen | o_szd.2213 |
| ft ↔ st | gerei**st**e | gerei**ft**e | o_szd.2213 |
| Fraktur a → Punkt | s**.g**en | s**ag**en | o_szd.2296 |
| Wortfragment halluziniert | Mitge**brine** | Mitbr**ingsel** | o_szd.2217 |
| Eigenname falsch | **Hayel** | **Hayek** | o_szd.2217 |
| Werktitel halluziniert | Demokratie **Lista** | Democratic **Vistas** | o_szd.2217 |
| D/W-Verwechslung | **Denn** sie wirklich | **Wenn** sie wirklich | o_szd.2249 |
| Fehlende Silbe | auf**hetzter** | auf**gehetzter** | o_szd.2249 |

**Ursache**: Gemini Flash Lite verwechselt visuell aehnliche Fraktur-Glyphen (ſ/f; ft/st-Ligaturen nahezu identisch). Bei Eigennamen und fremdsprachigen Werktiteln fehlt Kontextwissen. **Haeufigkeit**: ~28 Fehler in ~14.000 Fraktur-Zeichen (~0.2%).

### 9.2 Kurrent-Buchstabenverwechslungen (Schweregrad: hoch)

*Session 19 — 8 Korrespondenzen an Max Fleischer (~1901-1902), alle Kurrent.*

| Fehler | Transkription | Korrekt | Objekt |
|---|---|---|---|
| h ↔ I | muß ich jetzt **Ihre** schließen | muß ich jetzt **hier** schließen | o_szd.1079 |
| St ↔ H | **Hud. inr.** | **Stud. iur.** | o_szd.1081 |
| r ↔ v | gracioesa **devin** | gracioesa **darin** | o_szd.1081 |
| L ↔ B | **Besten** Gruss | **Liebsten** Gruss | o_szd.1100 |
| Nonsens | **Langentour Kantgewalt** | **Laufenden** | o_szd.1090 |

**Ursache**: Kurrent-Minuskeln weichen systematisch von Antiqua ab; Gemini (primaer auf Antiqua trainiert) erkennt die Unterschiede nicht zuverlaessig. Besonders betroffen: hastige Schrift auf kleinen Postkarten, rote Tinte auf Bildhintergrund. **Haeufigkeit**: 33 Fehler in 8 Objekten (~4/Objekt); Spread 90% (hastig) bis 99.7% (sauber). Groesster Einflussfaktor ist die Schriftqualitaet des Originals, nicht der Prompt.

**Besonders problematisch: Nonsens-Halluzination.** Bei unleserlichem Kurrent erfindet Gemini echte Woerter statt `[?]` zu setzen. Das macht `marker_density` als Quality-Signal **wertlos** — das Modell signalisiert Unsicherheit nicht (Konsequenz: in v1.5 aus `needs_review` entfernt).

### 9.3 Halluziniertes "An" auf Adressseiten (Schweregrad: niedrig)

In 3 von 8 Korrespondenz-Objekten halluziniert Gemini ein "An" vor dem Adressaten auf Postkarten-Adressseiten. **Fix**: Hinweis im Gruppen-Prompt I oder Post-Processing-Regel.

### 9.4 Grossschreibung (Schweregrad: niedrig)

| Fehler | Transkription | Korrekt | Objekt |
|---|---|---|---|
| Eigenname | zweig | Zweig | o_szd.127 (3x) |
| Buchtitel | silberne Saiten | Silberne Saiten | o_szd.2296 |
| Substantiv | hingabe | Hingabe | o_szd.2213 |

VLM normalisiert gelegentlich Grossschreibung weg, besonders bei Handschrift und Fraktur.

### 9.5 Fehlende Woerter/Zeichen (Schweregrad: mittel)

| Fehler | Transkription | Korrekt | Objekt |
|---|---|---|---|
| Fehlendes Wort | bloß angefuehlt | **nicht** bloß angefuehlt | o_szd.1888 |
| Fehlende Anfuehrung | ADEPTS IN SELF | **"**ADEPTS IN SELF | o_szd.102 |

### 9.6 Fremdsprachliche Fehler (Schweregrad: mittel)

| Fehler | Transkription | Korrekt | Objekt |
|---|---|---|---|
| Ital. Vokal | **titole** | **titolo** | o_szd.91 |
| Fehlende Silbe | **conten-te** | **contenen-te** | o_szd.91 |
| Ital. Vokal | **tiretura** | **tiratura** | o_szd.91 |
| Ortsname | **Komotan** | **Komotau** | o_szd.1106 |
| Datum | 30. Juli **1934** | 20. Juli **1934** | o_szd.1383 |

Bei fremdsprachigen Dokumenten fehlt teils Kontextwissen fuer Vokale und Ortsnamen; betrifft v.a. Kohlekopie-Typoskripte (schwacher Kontrast) und seltene Eigennamen.

### 9.7 Truncation: Unvollstaendige Transkriptionen (Schweregrad: kritisch, behoben)

*Entdeckt in Session 20, Root Cause und Fix in Phase A.*

**Root Cause**: `run_sample_batch.py` (seit 2026-12-25 geloescht) hatte `--max-images` mit Default 5; das initiale Sample kappte alle Objekte auf 5 Bilder, und `transcribe.py --all` uebersprang sie spaeter (skip-if-exists). Das Chunking war **nicht** der Fehler. `diagnose_truncation.py` fand 97 betroffene Objekte: 24 `max5_truncated`, 18 `vlm_mismatch` (VLM lieferte weniger Seiten), 26 `zero_pages` (API-Fehler). **Fix**: Default auf 0 (kein Limit); `transcribe.py` speichert `metadata.input_image_count_total` zur Erkennung; Re-Transkription mit `--force --chunk-size 20`.

The two edits for `o_szd.1888` describe the approved five-page version at `0c5cd1c`. Compare the first and third pages of `results/werke/o_szd.1888_gemini-3.1-flash-lite-preview.json` immediately before and after `dcfaa23`. The expanded version omits the negation and restores the earlier word division. Both readings persist in the Page-JSON and TEI at `a9bccaa`. In `results/groundtruth/o_szd.1888_gt_draft.json` the first page has `consensus_3of3` even though one variant lacks the negation. The criterion in `pipeline/generate_gt.py` is pairwise character error below two percent across the normalized page. It allows disagreement at a specific word.

In the same revision, page 4 of `o_szd.194` retained an empty transcription. The earlier note explained that writing showed through from the front. The later note describes a blank verso. Identical text alone cannot establish that the earlier judgement informed the later reading. Both expanded objects lack the earlier object approval. That approval covered only the earlier scope. Reassessing a passage requires its previous reading and rationale alongside the corresponding scan. A subsequent blind agent reading and a second image check on 12 December 2026 confirmed the negation on scan 1 (printed page 75). Scan 3 (printed page 76) reads “erhoben — Hand —”. The earlier “erhobene Hand” would be an emendation. Only the negation on scan 1 entered the derived local corpus as an agent reading. No human approval was assigned.

### 9.8 Strukturfehler bei tabellarischen Layouts (Schweregrad: hoch)

Auf der Volpone-Notiz steht die Ziffernfolge „10340“ rechts auf Höhe der Zeile „Okt 37“. Im gespeicherten Text von `o_szd.1475` steht „10 340“ hinter „Aug 39“. Eine Auswertung nach Transkriptionszeilen würde die Zahl damit einem anderen Monat und Jahr zuordnen. Welche Zahlung die Notiz belegt, bleibt eine eigene historische Frage. Die Währungsabkürzung ist unsicher.

Das Problem der Zeilenzuordnung war bereits im Prüfbericht vom 2. April 2026 vermerkt. Im Ergebnis-JSON unter `results/korrespondenzen/o_szd.1475_gemini-3.1-flash-lite-preview.json` stehen `agent_verified`, vier gemeldete Fehler und eine leere Liste `edited_pages`. Daraus geht nicht hervor, welcher einzelne Fehler bearbeitet wurde. Der Textvergleich zeigt, dass die August-Zuordnung im Ergebnis-JSON, im Page-JSON und in beiden TEI-Exporten erhalten blieb. Auf Scan 3 erscheint derselbe Text nochmals, weil die Aufnahme die beschriftete Seite mit Farbkarte zeigt.

Die isolierte Gegenprüfung verbindet den METS-Bestand 1475 mit der Katalog-PID 1338 über drei paarweise bytegleiche Bilder. Die Arbeitsfassung von 1338 ordnet die Zahl der Oktoberzeile zu und behandelt die Farbaufnahme als weitere Ansicht. Beide Lesungen beziehen sich auf dieselbe Bildgrundlage. Vor einer Aggregation sind die Zeilenzuordnung, die Zahl der Aufnahmen und die Stückidentität getrennt zu prüfen. Der Fall belegt die mögliche Auswirkung einer Zeilenverschiebung. Häufigkeit, Ursache und Schwere im Vergleich zu anderen Fehlerarten wurden damit nicht gemessen.


### 9.9 Text neben dem falschen Scan (Schweregrad: hoch)

Das Modell bekam die Scans eines Objekts gemeinsam und nummerierte die Seiten selbst. Wo es leere Seiten übersprang oder weiterzählte, rückten die folgenden Texte auf einen anderen Scan. Belegt am Bild ist das bei `o_szd.215` und `o_szd.2284` (Sichtprüfung durch Agenten, 2026-12-25, nicht menschlich bestätigt). Bei weiteren Objekten lieferte das Modell weniger Seiten, als Scans vorliegen, und der frühere Lauf füllte das Ende mit Leerseiten auf. Welcher Scan ausgelassen wurde, ist dort ungeprüft. Diese Objekte tragen den Grund `page_assignment_unclear`, und `quality_signals.unassigned_pages` nennt die Positionen der aufgefüllten Seiten. Erst bei künftigen Läufen stehen Texte ohne passenden Scan in der Ergebnisdatei unter `result.unassigned_pages`. Unter ihnen sind mit `o_szd.2213` und `o_szd.2217` zwei freigegebene und mit `o_szd.2264` und `o_szd.2322` zwei agentisch geprüfte Objekte.

Neue Läufe verlangen vom Modell je Seite den Namen des Bildes und ordnen danach zu. Der Bestand wird erst durch einen Neulauf oder eine Korrektur am Bild richtig. Das Signal findet nur Fälle, in denen die Nummern der Antwort nicht zu den Scans passen. Eine Verschiebung bei unauffälligen Nummern bleibt unerkannt.

---

## 10. Agententranskription als zweiter Erzeuger: Pilot 2026-11-10

Geprueft wurde, ob Claude-Code-Subagenten fehlende Seiten anstelle des Pipeline-Modells transkribieren koennen. Jeder Agent bekam den System-Prompt und die Gruppen-Instruktion im Wortlaut der Pipeline, den gespeicherten Objektkontext, Zusatzregeln aus [[transcription-guidelines]] und den bekannten Fehlerklassen (§9, Fehlersammlung Befunde 2 bis 5) und las nur lokale Ableitungen der Backup-Scans. Blind neu transkribiert wurden fuenf freigegebene Seiten (`o_szd.2213`, `o_szd.2296`, `o_szd.1083`, `o_szd.2846` je S. 1 mit Opus, `o_szd.100` S. 1 mit Sonnet).

Ergebnis gegen die freigegebene Fassung, Normalisierung nach [[transcription-guidelines]] §5, zeichengewichtete Levenshtein-CER: Agenten 6,1 Prozent, fruehere Gemini-Ausgabe 1,1 Prozent. Drei Einschraenkungen bestimmen die Deutung. Die Referenzen sind korrigierte Gemini-Ausgabe, uebernommene Lesungen und Konventionen (Klammeretiketten fuer Unterschriften, Zeileneinzug) zaehlen deshalb gegen jeden anderen Erzeuger. Mindestens zwei Referenzen enthalten sichtbare Lesefehler, an denen die Agentenlesung naeher am Bild liegt (`o_szd.1083`, `o_szd.2846`, Sichtpruefung der Session, nicht menschlich bestaetigt). Gemessen wurde mit Levenshtein-Distanz, weil `evaluate.cer()` damals auf `SequenceMatcher` beruhte, dessen Junk-Heuristik bei langen Texten die Ausrichtung verliert und CER-Werte ueber 1 erzeugt. Seit dem 2026-12-25 rechnet `evaluate.cer()` selbst mit Levenshtein-Distanz. Die gespeicherten Konsensusdateien (`*_consensus.json`) stammen vom alten Mass und bleiben als Beleg unveraendert. Einzelne Einstufungen fielen mit dem neuen Mass anders aus, bei `o_szd.2217` etwa `consensus_verified` statt `consensus_moderate`. Zusaetzlich trat eine bekannte Fehlerart auf, Ziffern-Normalisierung von Schreibmaschinen-„o“ zu „0“ (`o_szd.121`, Sonnet).

Das Weiterkriterium war damit nicht erfuellt, kein Agentenergebnis steht im Datenbestand. Ein belastbarer Vergleich braucht Referenzseiten, die nicht aus Gemini-Ausgabe hervorgegangen sind.
