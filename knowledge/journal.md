---
title: "Journal"
aliases: ["Journal", "Research Journal"]
project:
  name: "SZD OCR/HTR Pipeline"
  repository: "https://github.com/chpollin/szd-htr-ocr-pipeline"
method:
  name: "Promptotyping"
  url: "https://dhcraft.org/Promptotyping/"
template:
  name: "Vorlage Journal"
  version: 0.7
  url: "https://dhcraft.org/Promptotyping/promptotyping-document/journal"
  alias: "https://dhcraft.org/Promptotyping/#promptotyping-document-journal"
status: active
language: de
created: 2026-03-30
updated: 2026-12-27
authors: [Christopher Pollin]
related:
  - "[[plan]]"
  - "[[specification]]"
  - "[[transcription-verification]]"
  - "[[journal-archive]]"
---

# Journal

## Open

Die offenen Arbeiten stehen in [[plan]]. Für die Veröffentlichung gilt dort der Abschnitt „Veröffentlichung und Anschlussprojekt“. Die Beispiele für die Bildprüfung stehen im [Bericht vom 25. Dezember](../reports/uebergabe-2026-12-25.md).

- Fachredaktion. Bei der Volpone-Notiz die Zuordnung zur Zeile „Okt 37“ und die Lesung der Währungszeichen an Bild 1 prüfen. Bild 3 zeigt dieselbe Seite mit Farbkarte. Die Katalogbeziehung zwischen 1338 und 1475 bleibt bis zur Prüfung der Ingest-Geschichte offen. Belege in [[evaluation-results]] §9.8.
- Katalogredaktion. Bei 878, 883 und 1757 die abweichenden Verweise auf den Aufbewahrungsort anhand von `authority-check-v2.json` und SZDSTA.1 prüfen. Für die Bildpositionen gilt die Bildlektüre ab candidate-v7. Die Zuordnung von SZDAUT bleibt offen. Die gemeinsame Edition braucht noch das verbindliche Projektprofil und eine fachliche Prüfung der einzelnen Stücke.
- Projekt-Reviewer:in. Bei 2213, 2217, 2264 und 2322 am Bild prüfen, ob jeder Text beim richtigen Scan steht ([[evaluation-results]] §9.9). Bei 1083, 1270 und 2846 widersprechen Bildlesungen von Agenten dem freigegebenen Text ([[evaluation-results]] §9.11).
- Projekt-Reviewer:in. Die fünf Editionsregeln vom 2026-12-25 bestätigen, die Klammern im Bestand am Bild prüfen und an `o:szd.2215` die erste Rückfrage stellen ([[plan]] 4a).
- Projektleitung. Tag und Vorabversion auf GitHub anlegen, bei gewünschter DOI zuvor Zenodo prüfen. Der Neulauf bleibt zurückgestellt. Vor seinem Beginn sind Modell, Schlüssel, Kosten und Umfang des Nachzugs zu klären ([[plan]] 4b). Offen bleibt auch, ob [[converter-reference]] dem Exporter folgt oder umgekehrt.

## Einträge

Ältere Einträge sind zu Meilensteinen verdichtet, ihr voller Wortlaut steht in [[journal-archive]].

### 2026-12-27 Vorabversion und Reichweite der Messungen

- Anlass. Die Projektleitung hat die Vorbereitung der Vorabversion und die Kuration der Prüfergebnisse beauftragt.
- Befund. Unabhängige Agentenprüfungen und der Abgleich mit den Ergebnisdateien ergaben, dass weder der Objektstatus noch die letzte Änderung allein belegt, wer welche Textstelle geprüft hat. Die Korrekturen der Auswertung stehen im folgenden Eintrag.
- Geändert. [[transcription-verification]] beschreibt die beiden Referenzmengen. [[evaluation-results]] begrenzt die Aussage über frühere Freigaben. [[dia-xai-integration]] unterscheidet Prüfstatus, Eingriffe und Textdifferenz. [[plan]] verweist für die Veröffentlichung auf den geprüften Stand.
- Prüfstand. Die Vorabversion ist `reviewed`. Die fachliche Abnahme steht aus. Die Tests unter Windows und Linux liefen ohne die private TEI-Prüfung. Das lokale Prüfmaterial dafür fehlte.
- Belege. `92e265b5`, [Prüflauf zu b9c6552c](https://github.com/chpollin/szd-htr-ocr-pipeline/actions/runs/52078812034), [Changelog](../CHANGELOG.md), `tests/test_cer_from_edits.py`.

### 2026-12-27 Freigaben ohne belegte Prüfperson in der Korrekturauswertung

- Anlass. Bei der unabhängigen Prüfung vor der ersten Vorabversion fiel eine Abweichung von [[specification]] auf.
- Befund. Der Korrekturbericht zählte ältere Freigaben ohne belegte Prüfperson sowohl bei den bearbeiteten Seiten als auch bei den Objekten ohne Korrektur mit. Die Auswertung bestätigter Texte schloss sie bereits aus.
- Korrigiert. Beide Auswertungen prüfen jetzt die Angabe zur Prüfperson mit derselben Funktion. Offene Rückfragen schließen die betroffenen Seiten aus der Berechnung aus. Gespeicherte Änderungen auf diesen Seiten zählen weiterhin bei der Unterscheidung zwischen bearbeiteten und unveränderten Objekten. Fehlt die Quelle eines einzelnen Eingriffs oder ist sie unbekannt, bleibt die Korrekturquelle der Seite ungeklärt. Status und Rohdaten bleiben erhalten.
- Geändert. Die Anleitungen erläutern, welche Angaben beim Hochladen öffentlich werden.
- Belege. `tests/test_cer_from_edits.py`, `reports/cer-from-edits.md`, [[architecture]].

### 2026-12-25 Prompts gegen das Annotationsprotokoll abgeglichen

- Anlass. Auftrag, den gemeldeten Widerspruch bei Abkürzungen zu prüfen und die Wissensbasis abzuschließen.
- Befund. Das Protokoll verbietet das Auflösen eindeutig ([[transcription-guidelines]] §2.2). Neben dem Prompt der Gruppe I verlangte auch der Prompt der Gruppe A das Auflösen, dort bei Eigennamen.
- Geändert. Beide Prompts folgen dem Protokoll, `tests/test_prompts.py` prüft das. Die Änderung wirkt erst bei einem Neulauf.
- Korrigiert. Im Protokoll war die Nummer 4.5 doppelt vergeben und ein Absatz zu Farbkarten verschoben. Mehrere Hände steht jetzt in §4.6, farbige Annotationen in §4.7. [[governance]] nannte die Labels noch ungeregelt.
- Offen. Leere Felder und Tabellen sind in den Prompts der Gruppen C und E anders geregelt als im Protokoll ([[plan]] 4a).
- Belege. `tests/test_prompts.py`, [[editorial-methodology]], Abschnitt Regeln an mehreren Orten.

### 2026-12-25 Fünf Editionsregeln entschieden und umgesetzt

- Anlass. Auftrag, die Issues 1 und 2 zu lösen. Dafür fehlten Regeln zu den Befunden 2, 3, 5 und 6.
- Entschieden (Projektleitung). „Ja, alle fünf“ zu den vorgelegten Empfehlungen. Eine Abbildung steht als `[Abbildung]`, eine unlesbare Unterschrift als `[Unterschrift]`. Je Scan gilt nur das Sichtbare, ein angeschnittenes Wort endet mit `[...]`. Stempel und Randnotizen stehen im Text, moderne Bibliotheksstempel nicht. Die Form ist `[Marginalie: Text]`. Eine Umstellung steht als Streichung und Einfügung.
- Geändert. [[transcription-guidelines]], Projektseite, System-Prompt, Prompts der Gruppen C, F, H und I und zu `o_szd.1056`, Werkzeugleiste, Leseansicht, CER-Normalisierung und TEI-Export. Die frühere Form `[Marginalie:] Text` bleibt lesbar. Eine mehrwortige Einfügung wird nur ausgezeichnet, wenn derselbe Wortlaut auf der Seite auch gestrichen steht.
- Geändert. Der Katalog hat den Hinweis „Klammern prüfen“. Seiten mit offener Rückfrage zählen nicht für die CER. Noch ist keine Rückfrage gestellt. Die Normalisierung entfernt jetzt auch die Labels `[Poststempel: …]` und `[Unterschrift]`. Dadurch sinkt die CER von `o_szd.1268`, Seite 6, der Bericht zu den Korrekturen ist neu erzeugt. Die Zahlen in [[evaluation-results]] bleiben gleich.
- Verworfen. Automatisches Ersetzen der vorhandenen Klammern, weil in manchen gedruckter Text steckt (`o_szd.2286`).
- Geändert. Issue 1 und 2 sind mit Zustimmung der Projektleitung kommentiert und geschlossen. Der flüssig umgedichtete Text (Befund 4) steht als Issue 3.
- Offen. Die Prompts wirken erst bei einem Neulauf, ihre Wirkung ist nicht gemessen. Kein gespeicherter Text wurde geändert.
- Belege. `tests/test_evaluate.py`, `tests/test_viewer_data.py`, `tests/test_viewer_browser.py`, `pipeline/test_marker_enrich.py`, `pipeline/test_report_cer_confirmed.py`.

### 2026-12-25 verdichtet 2026-03-30 bis 2026-12-23

- Ausgangsstand. `95caf87a`.
- Bereich. Alle Einträge vom 2026-03-30 bis 2026-12-23.
- Geändert. 83 Einträge stehen im Wortlaut in [[journal-archive]], hier bleiben sechs Meilensteine mit den Entscheidungen, Korrekturen und verworfenen Alternativen im Wortlaut.
- Belege. `95caf87a`, [[journal-archive]].

### 2026-12-25 Wissensbasis gegen Code und Daten geprüft

- Anlass. Auftrag, die Wissensbasis zu kuratieren und bleibende Befunde einzuarbeiten.
- Befund. Drei lesende Agenten prüften die Dokumente, jede übernommene Stelle wurde an Datei oder Daten nachgeprüft. Veraltet waren vor allem Katalogzahlen, entfernte Ansichten, die Herkunft der Rechteangabe und die Aussage, der TEI-Export stimme bytegenau mit seinem Vorbild überein. 117 Objekte des Nachzugs fehlten im Plan.
- Korrigiert. `evaluate.py` brach ohne `--json` ab und entfernte die Labels `[quer:]` und `[kopf:]` nicht, obwohl das Annotationsprotokoll das verlangt.
- Geändert. Aus dem Journal in die Dokumente kamen Fehlerarten ohne Signal, Lesefehler in freigegebenen Texten und das Experiment vom 2026-06-09 ([[evaluation-results]] §9.10, §9.11, §11), die bytegleichen Dubletten und die Eigenheiten von GAMS ([[data]]) und die Grenzen der Tests ([[architecture]]).
- Offen. [[converter-reference]] ist ein übernommener Vertrag und blieb unverändert, obwohl der Exporter davon abweicht. Externe Quellen, Faksimiles und der lokale TEI-Prüfordner wurden nicht nachgeprüft, eine Belegprüfung gegen Literatur fand nicht statt.
- Belege. `tests/test_evaluate.py`, `results/`, `data/`, `docs/catalog.json`.

### 2026-12-25 Alle Transkriptionen unter CC BY 4.0

- Anlass. Frage an die Projektleitung, ob Texte mit ungeklärten Rechten öffentlich bleiben.
- Entschieden (Projektleitung). „alle texte cc-by“. Die Transkriptionen stehen einschließlich der Briefkonvolute SZ-AAL und der Bestände 99001 bis 99005 unter CC BY 4.0 und bleiben öffentlich. Als Version gilt 4.0 wie bei der Dokumentation.
- Geändert. README, Projektseite, [[project]], [[plan]] und die Übergabeliste. Für Faksimiles und Exporte gilt weiter die Angabe von GAMS, die übernommenen Katalogdateien behalten die Lizenz aus ihrem Header.
- Belege. `README.md`, Abschnitte Data and rights und Licence and citation.

### 2026-12-25 Befunde der unabhängigen Release-Prüfung behoben

- Anlass. Eine unabhängige Prüfung des veröffentlichten Stands `291c5c9` vor der ersten Versionsnummer, beauftragt von der Projektleitung.
- Befund. Die Meldung zu einer unbekannten Objektadresse stand in der ausgeblendeten Navigationszeile. Der Test fand sie trotzdem, weil er auch unsichtbaren Text las. Die Seitennotiz zu `o_szd.2215`, Seite 1, nannte Vornamen und hieß „Notiz des Modells“, obwohl ein Agent sie überarbeitet hatte.
- Befund. Die Exporte nannten als Rechteinhaber nur „CC-BY“. Das METS von GAMS nennt bei allen Objekten mit Export außer `o_szd.263` und `o_szd.947` „Literaturarchiv Salzburg, https://stefanzweig.digital, CC-BY“ (abgefragt am 2026-12-25). Vier Katalogdateien stehen nach ihrem Header unter CC BY-NC 4.0, was nirgends erwähnt war.
- Geändert. METS, Page-JSON und TEI geben die Angabe von GAMS wörtlich wieder. Bei 263 und 947 entfällt die Rechteangabe, sie stammte aus einem früheren Vorgabewert. README, Projektseite und [[project]] nennen die Lizenz der Katalogdateien. Der Widerspruch zwischen CC BY und CC BY-NC liegt beim Archiv.
- Geändert. `o:szd.99001` bis `o:szd.99005` heißen im Katalog „Dublette von …“, die Gesamtzahl nennt sie. Der Modellvergleich nennt „Abweichung“ statt „CER“, weil die Zahl keine Fehlerrate ist.
- Entschieden. Die Übergabeliste sieht 0.1.0 als Vorabversion statt 1.0.0 vor, weil keine fachkundige Person den Stand angenommen hat und Datenformate offen sind. Die Nummer steht bis zum Release in keiner anderen Datei.
- Korrigiert. Die Story zum Gegenlesen und Freigeben galt in [[specification]] als validiert. Der Eintrag zu Session 26 belegt nur das Statusmodell, sie ist wieder ein Vorschlag.
- Geändert. Auf Wunsch der Projektleitung nennt [[specification]] neun nummerierte User Stories mit Akzeptanzkriterium, Status und heutigem Stand, darunter ein neues Epic für Forschende. Offen ist dort vor allem die Suche im Wortlaut.
- Korrigiert. Eine zweite unabhängige Prüfung fand Prozentwerte über 100 beim Modellvergleich (`o:szd.206`, `o:szd.1081`). Der Viewer nennt sie jetzt „über 100 %“ und spricht nicht mehr vom Anteil der Zeichen. Die Exporte übernehmen eine Lizenz aus dem Backup nur noch zusammen mit einem Rechteinhaber.
- Korrigiert. Lehnte `serve.py` eine Anfrage ab, bevor sie ganz gelesen war, konnte Windows die Antwort verwerfen, und der Viewer sah einen gestoppten Server. Der Server liest den Rest jetzt noch höchstens eine Sekunde lang. Der Test dazu in `tests/test_save_path.py` schlägt mit dem früheren Stand fehl.
- Belege. `tests/test_viewer_browser.py`, `tests/test_exports.py`, `reports/uebergabe-2026-12-25.md`.

### 2026-12-25 Hinweis zum Experiment als Teil der Kopfzeile

- Anlass. Rückmeldung der Projektleitung zur veröffentlichten Seite. Die Plakette „Entwickelt mit Claude Code“ und der Absatz über dem Katalog sollen zusammen als „Agentic Research Software“ erscheinen, der Untertitel der Kopfzeile entfällt.
- Geändert. Neben dem Titel steht in jeder Ansicht „Agentic Research Software“ mit Tooltip. Ein Klick öffnet den vollständigen Hinweis. Das ersetzt den am 2026-11-10 festgelegten Ort über dem Katalog, der Absatz im README bleibt. Auf dem Telefon fehlte die Plakette, das neue Element ist dort sichtbar.
- Geändert. Auf weitere Rückmeldung ist der Kopf des Katalogs kompakter. Der Prüfstand steht mit der Trefferzahl in einer Zeile über der Tabelle und zählt innerhalb der gesetzten Filter, doppelte Angaben entfallen, „Katalog“ steht in der Navigation, GitHub im Fuß.
- Geändert. Prüfstatus und Zusätze erscheinen überall mit denselben Icons und Farben und mit Tooltip, in der Tabelle ohne Wort, weil die Zeile darüber die Legende ist. Die anklickbaren Signal-Kästchen in der Tabelle entfallen, nach Signalen filtert „Hinweise“.
- Entschieden (Projektleitung). Die Statistikseite entfällt mit Chart.js, letzte Fassung in `89ce04d`. Den Prüfstand zeigt der Katalog.
- Befund. Der Statusfilter mischte vier Prüfstatus mit vier Zusätzen. „Danach korrigiert“ fehlte in der Anzeige bei Agent-geprüften Objekten, der Fuß nannte CC BY für alle Faksimiles, obwohl die Rechte für einen Teil nicht geklärt sind.
- Entschieden (Projektleitung). Status und Hinweise sind getrennte Filter, die Filter nach Lieferung und Selbsteinschätzung entfallen. Hilfe und Projektbeschreibung stehen gekürzt auf einer deutschen Seite. Die README wird nicht mehr dargestellt, `build_about()` und `about.json` entfallen.
- Entschieden (Projektleitung). Die Projektseite heißt im Menü „About“ und nimmt die Editionsrichtlinien auf, das Panel im Viewer entfällt. Titel, Signatur und Navigation des Viewers stehen in einer Zeile.
- Geändert. Die Bedienelemente des Viewers waren Schriftzeichen aus verschiedenen Schriften und verwenden jetzt einen Satz Icons. Umfang, Modell und Notizen des Modells sind unter „Details“ eingeklappt.
- Befund. Bei `o_szd.2225` steht auf den Rückseiten 2, 4 und 6 die durchscheinende Schrift der Vorderseite als Text, obwohl Regel 9 des System-Prompts das ausschließt ([[transcription-verification]] §4.3). Die Texte sind nicht geändert.
- Entschieden (Projektleitung). Der Katalog zeigt und filtert den Hinweis „Durchscheinende Schrift“. Er verlangt neben der Notiz des Modells, dass der Text auf einer weiteren Seite steht, weil die Notiz allein auch blasse Tinte und zu Recht ausgelassene Schrift nennt. Je Objekt ist eine Trefferseite am Bild angesehen, die meisten zeigen spiegelverkehrte Schrift.
- Entschieden (Projektleitung). Das Telefon ist eine Leseansicht. Lange Statusangaben überdeckten dort die Titel, das ist behoben.
- Geändert. `freeze_tei_inputs.py` und [[tei-working-edition]] nennen statt des aufgelösten Arbeitsordners SZD-split den Commit 21da2ddb aus `chpollin/SZD`.
- Korrigiert. Ein Browsertest fiel unter Last gelegentlich durch, weil der Browser fast so lange stillstand, wie der Test wartete. Die Wartezeit der Browsertests ist verlängert.
- Belege. `tests/test_viewer_browser.py`, Ansicht bei 1280 und 360 Pixel Breite.

### 2026-12-25 Werkzeug geprüft, überarbeitet und abgeschlossen

- Anlass. Auftrag der Projektleitung, Pipeline, Prüfserver, Viewer, Exporte, Tests und Dokumentation als fertiges Werkzeug abzuschließen.
- Befund. Eine Seitenkorrektur gab das ganze Objekt frei. Änderungen durch Skripte ohne neuen Zeitstempel blieben beim Speichern unbemerkt. `transcribe.py` nummerierte Seiten nach der Zählung des Modells, bei einem Teil der Objekte steht Text deshalb neben einem falschen oder unklaren Scan ([[evaluation-results]] §9.9). `evaluate.cer()` maß bei langen Texten falsch. Page-JSON und METS vieler korrigierter Objekte zeigten den Text vor der Korrektur.
- Entschieden (Projektleitung). Eine Korrektur speichert nur den Text. Das Repository enthält kein Manuskript.
- Entschieden (Agent). Status nach einer Korrektur, Rückfragen als Feld `consult`, Signale als Stand der Maschinenfassung und kein voreingestelltes Modell. Begründungen im Entscheidungslog von [[specification]].
- Korrigiert. Die Korpus-CER von 0,962 Prozent beruht auf agentischen Korrekturen. Die Berichtigung stand bisher nur im Journal und im Manuskript und steht jetzt in [[evaluation-results]].
- Geändert. Konfliktprüfung über einen Fingerabdruck, Freigabe zurücknehmen, Rückfragen (Issue 2), Zuordnung über Bildnamen und `--incomplete`, Schutz menschlicher Arbeit vor einem Neulauf, Schema mit `gt_verified`, veraltete Exporte erneuert. Entfernt sind der Review-Import aus Browser-Exporten, die GT-Ansicht und fünf abgeschlossene Migrationsskripte. Die Skripte der TEI-Arbeitsfassung liegen unter `pipeline/edition/`. `SETUP-REVIEW-KURZ.md` ist in `SETUP-REVIEW.md` aufgegangen.
- Erledigt. Die fünf Restpunkte des Speicherwegs aus `## Open`, nämlich gehaltene Taste auf der Rückfrage, fehlendes Zeitlimit der Abfragen, zurückkehrender verworfener Text aus einem zweiten Fenster, stumm scheiterndes Neuladen und Bearbeiten nach gescheitertem Erstladen.
- Abnahme. Drei Agenten, die nicht beteiligt waren, haben das Werkzeug nur nach der README eingerichtet, gezielt zu brechen versucht und den ganzen Diff gelesen. Behoben sind danach unter anderem eine Rückfrage, die das Fenster unbemerkt auf einen fremden Stand hob, ein Neulauf, der eine währenddessen erteilte Freigabe überschrieb, eine Endlosschleife nach Freigabe und Rücknahme, eine Agent-Prüfung, die nach Freigabe, Korrektur und Rücknahme auch für den neuen Text galt, und die fehlende Erneuerung der Exporte beim Veröffentlichen (`pipeline/publish.py`).
- Verworfen. Signale nach Korrekturen neu zu berechnen und bestehende Seitenzuordnungen ohne Bildvergleich zu ändern.
- Unverändert. Transkriptionstexte und vergebene Freigaben.
- Übergabe. Der Ordner `paper/` ist gelöscht, letzte Fassung in `feae6dc`. Sein Projektwissen steht in [[editorial-methodology]], [[evaluation-results]] und [[project]]. Offenes nach Zuständigkeit in `reports/uebergabe-2026-12-25.md`.
- Belege. `54c3778` und die folgenden Commits dieses Tages, `tests/test_save_path.py`, `tests/test_trust_tiers.py`, `tests/test_transcribe.py`, `tests/test_exports.py`, `tests/test_viewer_browser.py`.

### 2026-12-24 Nachfrage nach fremder Änderung

- Anlass. Nachprüfung von `18f42df`.
- Befund. Bei einem Doppelklick mit üblichem Abstand waren Konflikt und Neuladen schon vor dem zweiten Klick fertig. Der neue Stand galt damit als gesehen, und der zweite Klick gab ihn frei.
- Geändert. Der Viewer merkt sich je Objekt eine fremde Änderung, die er beim Konflikt oder beim erneuten Öffnen bemerkt, und fragt vor der nächsten Freigabe nach. Der Merker gilt je Fenster bis zum Neuladen der Seite. Antwortet `/api/object` nicht, endet das Warten nach zehn Sekunden mit dem zuletzt geladenen Stand. Ein Text, den ein anderes Fenster schon gespeichert hat, löst beim Schließen keine Warnung mehr aus.
- Beleg. `tests/test_viewer_browser.py`, Fälle mit 40, 150 und 400 ms Abstand sowie die Gegenprobe mit Bestätigung.

### 2026-12-24 Freigabe an den gesehenen Stand gebunden

- Anlass. Eine unabhängige Prüfung des Umbaus im folgenden Eintrag.
- Befund. Durch die Warteschlange galt eine Freigabe für den Prüfstand beim Ausführen statt beim Klick. Ein Doppelklick auf Approve gab so eine fremde, nicht gesehene Fassung frei. Beim Objektwechsel wirkten die Knöpfe schon auf das neue Objekt, während das alte noch zu sehen war. Seitensprung, Neuladen und Schließen verwarfen getippten Text. Bei vollem Browserspeicher behauptete die Meldung, der Text bleibe erhalten.
- Geändert. `docs/app.js` merkt sich den Prüfstand beim Klick und lässt ihn nur durch eigene Speicherungen fortschreiben. Regeln in [[specification]], Viewer und Bearbeitung. `serve.py` verbietet das Einbetten ([[architecture]], Sicherheit). Approve auf ein in diesem Browser schon freigegebenes Objekt speichert einen offenen Text und gibt erneut frei, statt nur die Markierung zu entfernen.
- Beleg. `tests/test_viewer_browser.py` und `tests/test_save_path.py`. Die Fälle zu den Befunden schlagen mit `d850d79` fehl.

### 2026-12-24 Textverlust beim Speichern im Viewer behoben

- Anlass. Drei nachgestellte Fehler. Von zwei Fenstern verlor eines seinen Text, eine Freigabe nach einer abgelehnten Speicherung verlor oder überschrieb Text, und die zweite von zwei schnellen Speicherungen wurde abgelehnt.
- Befund. Jedes Fenster schrieb seine ganze Liste nicht gespeicherter Texte über die der anderen. Jede Speicherung ging sofort ab und nannte den Prüfstand vor der Antwort auf die vorige. GT Verify prüfte nur den ersten nicht gespeicherten Text auf seinen Stand. Approve prüfte keinen, und beide ließen getippten Text aus. In `serve.py` lag zwischen Prüfung und Schreiben keine Sperre, und ein abgebrochener Schreibvorgang hinterließ eine unvollständige Ergebnisdatei.
- Entschieden. Der Entwurf aus `ed206a7` gilt. Eine abgelehnte Korrektur wird auch dann nicht automatisch übernommen, wenn die fremde Änderung eine andere Seite betraf.
- Geändert. `docs/app.js` führt je Objekt eine Warteschlange und hält im Browser nur nicht gespeicherte Texte. „Gespeichert“ erscheint erst nach der Antwort des Servers, und ein Seitenwechsel speichert einen unveränderten Text nicht noch einmal. Wer die Ansicht über die Adresse verlässt, verliert getippten Text nicht mehr. `serve.py` sperrt, schreibt über eine temporäre Datei, prüft Origin und Content-Type und lehnt eine Seitennummer ab, die `page_position` widerspricht. Regeln in [[specification]], Viewer und Bearbeitung, und [[architecture]], Sicherheit.
- Beleg. `tests/test_save_path.py` und `tests/test_viewer_browser.py`. Die Fälle zu den drei Fehlern, zu fremden Anfragen, zu widersprüchlichen Seiten und zum abgebrochenen Schreiben schlagen mit dem Code von `ae8ea7b` fehl. Ergebnisdateien und Viewer-Daten sind unverändert.

### 2026-12-16–2026-12-23 Prüfwerkzeug, Freigaben und Wissensbasis

- Befund. Tests, Viewer und Prüfserver erhielten verlässliche Seitenzuordnung und Konfliktprüfung. Die Wissensbasis wurde geteilt und aus der Webansicht genommen.
- 2026-12-23. Dokumentation am Code geprüft
  - Entschieden. Das Review-Modell steht nur in [[specification]], [[transcription-verification]] nennt die Folgen für die Verfahren.
  - Korrigiert. README und [[architecture]] nennen, dass das voreingestellte Transkriptionsmodell abgeschaltet ist. Der PAGE-XML-Import in [[page-json-architecture]] ist als nicht umgesetzt bezeichnet, die Layout-Verifikation in [[layout-analysis-architecture]] als Teil des kombinierten Aufrufs.
- 2026-12-23. Weiterkorrigieren nach dem Neuladen ohne neuen Aufbau
  - Anlass. Entscheidung der Projektleitung zu einem Befund des vorigen Eintrags. Nach einem Neuladen lehnte `serve.py` weitere Korrekturen an einem schon bearbeiteten Objekt ab, bis `build_viewer_data.py` gelaufen war, weil der Viewer den Prüfzeitpunkt nur aus den gebauten Daten kannte.
  - Entschieden. Eine nicht gespeicherte Fassung im Browser behält den Prüfzeitpunkt, zu dem sie entstand. Sonst würde sie nach dem Neuladen eine fremde Änderung überschreiben. Sie bleibt abgelehnt, bis sie mit „Seite“ zurückgesetzt ist.
  - Korrigiert. Wer eine gespeicherte Korrektur auf den zuerst geladenen Text zurücksetzte, sah sie zurückgesetzt, gespeichert wurde das nicht. Eine Suche, die während des Ladens getippt wurde, ging verloren.
- 2026-12-23. Prüflücken bei Seitenzuordnung, Freigabestatus und Prüfwerkzeug geschlossen
  - Korrigiert. `import_reviews.py` ordnete Korrekturen über die Seitennummer zu und schrieb bei doppelter Nummer in die letzte Seite. Es verwendet jetzt die Zuordnung von `serve.py` und lehnt mehrdeutige Exporte ab.
  - Korrigiert. Nach der ersten Korrektur an einem Objekt ohne `review` merkte sich der Viewer den neuen Zeitstempel nicht. Jede weitere Korrektur in derselben Sitzung wurde als Konflikt (409) abgewiesen und nicht gespeichert.
- 2026-12-23. Vier Anzeigefehler der öffentlichen Ansicht behoben
  - Nachgebessert nach einer unabhängigen Gegenprüfung. Das Diagramm nennt seine beiden Teile „Ungeprüft, ohne Signal“ und „Ungeprüft, zuerst sichten“, weil „Ungeprüft“ im Katalog beide umfasst. Der Hinweis bei einem nicht geladenen Bild behauptet nicht mehr, dass es kein Faksimile gibt. Der Katalog fragt lokale Scans öffentlich nicht mehr an.
- 2026-12-22. Freigaben ohne festgehaltene Prüfende gekennzeichnet
  - Entschieden. Die Projektleitung lässt die betroffenen Freigaben mit „Freigegeben, Prüfende:r nicht festgehalten“ kennzeichnen, auch in der öffentlichen Ansicht. Status, Text und Zeitpunkt bleiben.
  - Korrigiert. Der Viewer zählte Objekte mit `review.status` `gt_verified` nicht als Mensch-geprüft. Betroffen waren 2220 und 3202.
- 2026-12-17. Wissensbasis geteilt und aus der Webansicht genommen
  - Entschieden. Die Webansicht zeigt nur noch die README als Projektseite, weil Arbeitsstände und interne Notizen nicht als Webseiten ausgeliefert werden sollen. Die Dokumente bleiben im öffentlichen Repository lesbar und sind dort verlinkt.
  - Entschieden. Die wörtliche Antragspassage in [[dia-xai-integration]] §2 ist nach Entscheidung der Projektleitung durch eine eigene Beschreibung ersetzt.
- 2026-12-17. Reichweite der menschlichen Prüfungen ausgewertet
  - Entschieden. Eine blinde Vergleichstranskription von 10 bis 15 Seiten in Zweigs Handschrift war zunächst vorgesehen und wurde am selben Tag verworfen, weil dafür niemand zur Verfügung steht. Berichtet wird die CER gegen die menschlich korrigierte Referenz der Projekt-Reviewer:in, als vermutliche Untergrenze.
- 2026-12-17. Neulauf zurückgestellt, Reichweite der CER geklärt
  - Entschieden. Der Neulauf ist zurückgestellt. `gemini-4-hydrogen` ist als Modell vorgeschlagen, die Wahl fällt erst vor einem Lauf.
- 2026-12-16. Offline-Bugfix-Paket: API-Fehlerklassifikation, Seitenadressierung und Review-Schutz
  - Entschieden und korrigiert. `_is_retryable_api_error()` in `pipeline/transcribe.py` trennt transiente Fehler (`429`, `503`, `504`, `resource_exhausted`, `rate limit`, `quota`, `timeout`, `deadline`, `unavailable`) von nicht wiederholbaren Client-/Auth-Fehlern (`400`, `401`, `403`, `404`). `pipeline/build_viewer_data.py` ergänzt die einsbasierte `page_position` je realer Seite sowie `hasTranscribedPages` je Objekt. `pipeline/serve.py` löst zuerst über `page_position` auf (Fallback auf eindeutiges `page`, HTTP 409 bei Mehrdeutigkeit), sperrt Objekte mit leerem `result.pages` (HTTP 400), prüft `expected_reviewed_at` (HTTP 409), vereinigt `edited_pages`, protokolliert Notizänderungen nur bei tatsächlicher Änderung und erhält übrige Review-Felder ohne Neuberechnung von `quality_signals`. `docs/app.js` sendet `page_position` und `expected_reviewed_at`, sperrt Edit/Approve/GT-Verify ohne transkribierte Seiten und meldet Konflikte und Speicherfehler per Toast.
- Belege. `4c81570`, `a0a19fa`. Wortlaut im [[journal-archive]].

### 2026-12-10–2026-12-12 TEI-Arbeitsfassung und Bildprüfung

- Befund. Aus dem Bestand entstand eine lokale TEI-Arbeitsfassung (candidate-v4 bis v13), deren Stand [[tei-working-edition]] beschreibt. Projektwissen aus dem Vault kam in die Wissensbasis.
- 2026-12-12. Dokumentationsabgleich nach v13
  - Korrigiert. [[data]] trennt Backup und Bildprüfung und beschreibt das Risiko der doppelten Seitennummer bei 351. [[specification]] und [[page-json-architecture]] unterscheiden den implementierten Export vom Zielmapping. Der betroffene Speicherpfad wurde nur gelesen. [[review-findings]] B-07 unterscheidet den inzwischen vorhandenen Bildplatzhalter von der fehlenden Lesung. [[governance]] trennt wörtlich erhaltene Marker von ihrer TEI-Auszeichnung.
- 2026-12-12. Bildklassifikation, candidate-v13
  - Entschieden und korrigiert. Die Zettelrückseite bei 71/48 separat lesen und den Hintergrund nur einmal zählen. Bei 76 sieben Teillesungen statt der fehlerhaften Einfügungsketten. Keine pauschale Neutranskription.
- 2026-12-12. Abgleich der Textzeugen, candidate-v12
  - Entschieden. Nur lokal zugeordnete Lesungen verwenden und ältere Texte vollständig erhalten. Die Ursachen umfassen Bestandswechsel, Mehrfachaufnahmen, verschobene Seiten, Parserfehler und unvollständige Antworten. Die Differenz ist keine Zahl nachgewiesener Exportfehler.
  - Korrigiert. Auf 268/315 ersetzt „erbärmlich“ ein getilgtes Wort vor „arm“. Die Zwischenfassung v10 wiederholte den Zusatz vor „brennenden Zorn“. Ungelesene Wörter bleiben offen. Bei 143/161–180 ist Formulardruck sichtbar. Daraus folgt kein Vertragsabschluss.
- 2026-12-12. M12-Fortsetzung, candidate-v6
  - Korrigiert. Zwei Bildlesungen stützen die Textanfänge bei 2373, 2376, 2611 und 3450. Die restlichen Passagen sind offen. Bei 1475 folgt die Zahl der Oktoberzeile und die Farbaufnahme wiederholt den Text nicht. Eine unabhängige Gegenprüfung fand in v5 die fremde Objektkennung im Textkörper. V6 prüft die Übereinstimmung der Kennungen im gesamten Bestand.
- 2026-12-12. Projektinterne Kuration des Prüfstands
  - Korrigiert. [[transcription-verification]] §8.1 und §9.8 trennen Prüfsignal, Textänderung und fachliches Urteil. Die Rangfolge der Fehlerarten war unbelegt. [[specification]], [[data]] und [[plan]] grenzen Status, Zähleinheit und Browserprüfung ein.
- 2026-12-12. M12, isolierte SZD-Arbeitsfassung
  - Korrigiert. 2780 enthält den am Druck belegten Zeilenwechsel zwischen „Reich“ und „besaß“. 1338 und 3528 haben vorläufige Lesungen. Sieben abgetrennte Katalogverweise erhalten explizite Dateiziele. Bei 878, 883 und 1757 verweist der Aufbewahrungsort auf eine Personenkennung. Der Vorschlag SZDSTA.1 bleibt außerhalb der Quelltexte.
  - Entschieden. Keine Zusammenlegung von PIDs, keine Übernahme in die gemeinsame Edition. Bei 1618 fehlen Bilder 3 und 4, bei 231 die Positionen 96 und 188 bis 192, bei 2340 Bild 3, bei 2430 die Bilder 2 bis 7, bei 2454 Bild 7, bei 2934 Bild 6, bei 524 Bild 2 und bei 672 alle drei Bilder. Für 231 widersprechen sich die Längen der Listen. Die TEIs 1877, 2539, 2960 und 672 enthalten nur Lücken im Text. 997 SZDAUT-Beschreibungen bleiben ohne bestätigte Objektzuordnung.
- 2026-12-12. Bildprüfung der Referenz
  - Entschieden. Objektstatus und Prüfung einer konkreten Stelle bleiben getrennt. Bei P10 umfassen die Bildlesungen auch die Briefmarken. P12 hat zusätzliche Randtexte. Beide Fälle bleiben außerhalb des gepaarten Vergleichs.
  - Korrigiert. Nur der zweite lokale Export enthält die drei punktuellen Änderungen auf P09. Die Quelldaten blieben erhalten.
- 2026-12-12. Basis-TEI und Zeichenfehlerrate
  - Entschieden. Im separaten Export bleiben Lücken und mehrdeutige Seitenbindungen sichtbar. Bei `o_szd.1888` bestätigt die Bildprüfung die Negation auf Scan 1. Auf Scan 3 stehen im Druck zwei Striche um das Wort Hand.
  - Korrigiert. Der Vergleich mit den bestätigten Texten ergibt 1.603 Editieroperationen bei 251.061 Referenzzeichen. Die Auswertung ausschließlich bearbeiteter Seiten trennt die Korrekturquellen.
- 2026-12-12. Reichweite früherer Freigaben nach einem Neulauf
  - Entschieden. Der Vergleich unterscheidet den Seitenkonsens, die Lesart und den Umfang der Objektfreigabe.
  - Korrigiert. Die Beispiele in §9.5 sind in §9.7 dem früheren Stand zugeordnet. Die Daten und Freigaben blieben unverändert.
- 2026-12-10. Vault-Projektwissen in die Wissensbasis übernommen
  - Anlass: Entscheidung des Operators, das Vault-Projektdokument zu SZD-HTR auf ein operatives Projektwissensdokument mit Verweisen zu kürzen, nachdem sein nur dort geführter Inhalt in die Wissensbasis übernommen ist.
  - Entschieden: Der CER-Entwurf und `source_check_status` stehen als Vorschläge ohne Umsetzung in der Wissensbasis, die Entscheidungen als offen in [[plan]]. Die Dokumente bleiben nach der Projektentscheidung in [[INDEX]] deutsch.
- Belege. `6105e12`, `68a7ed4`, `98216ae`, `dcfaa23`, `0c5cd1c`, `a9bccaa`, `a9ac846`. Wortlaut im [[journal-archive]].

### 2026-10-28–2026-11-29 Vergleichsfassungen, Zeichenfehlerrate und Vorlagen

- Befund. Die CER gegen bestätigte Texte wurde nachrechenbar, menschlich bestätigte Fassungen eingefroren und die Wissensbasis an den Vorlagen ausgerichtet. Ergebnisse in [[evaluation-results]].
- 2026-11-29. Export für o_szd.2215 reproduzierbar gemacht
  - Entschieden: Für dieses Objekt gelten die bereits veröffentlichten Seitennotizen als Vorgabe für den Page-JSON-Export. Die TEI dokumentiert den Geltungsbereich, wenn der gespeicherte Status `approved` und der Text der belegten Fassung entsprechen.
  - Korrigiert: Der wiederholte Export übernimmt die öffentlichen Notizen und kennzeichnet die Prüfung des gedruckten Textes in beiden TEI-Fassungen.
- 2026-11-29. Export für o_szd.2215 nachgezogen
  - Entschieden: Die drei Exportfassungen werden nachgezogen. Der Geltungsbereich der historischen Prüfung wird in der Dokumentation festgehalten.
  - Korrigiert: Lesung und überlieferter Status stimmen mit der Quelle überein. Die angereicherte TEI bewahrt die Unsicherheitsmarkierungen.
- 2026-11-18. Impressumslink im Footer des Viewers
  - Anlass: Entscheidung des Operators vom 2026-11-18, dass jede öffentliche Projektseite auf das gemeinsame Impressum https://dhcraft.org/imprint/ verweist.
  - Entschieden: Der Footer erhält eine Zeile mit dem ausgeschriebenen Link, sonst bleibt er unverändert.
- 2026-11-15. Zeichenfehlerrate gegen bestätigte Texte nachrechenbar gemacht
  - Entschieden: Die Zahl des Skripts gilt, der Artikel wird angeglichen. `report_cer_from_edits.py` bleibt für die bearbeiteten Seiten je Korrekturquelle zuständig.
- 2026-11-14. Auflösung von handoff.md
  - Anlass: Entscheidung des Operators vom 2026-11-14, dass ein Promptotyping-Repository kein `knowledge/handoff.md` mehr führt.
  - Entschieden: Übernommen wurde nichts, `## Open` steht auf `Nothing open.`. Das Journal beginnt mit `## Open`, das hält, was die nächste Session zum Weiterarbeiten braucht.
- 2026-11-10. Agententranskription der unvollständigen Objekte: Pilot trägt nicht
  - Anlass: Entscheidung der Projektleitung, die unvollständigen Objekte ohne API-Schlüssel mit Claude-Code-Subagenten zu transkribieren; die fünf Objekte mit Bildlücken im Backup bleiben unverändert.
  - Entschieden: Das Weiterkriterium des Auftrags (nicht schlechter als die bisherige Modellausgabe, keine bekannte Fehlerart) ist nicht erfüllt, deshalb kein Durchlauf. Auch die drei Pilotobjekte (`o_szd.121`, `o_szd.1546`, `o_szd.2302`) gehen nicht in `results/`, weil ihre Übernahme ein Dateiformat für einen zweiten Erzeuger und eine Änderung an `build_viewer_data.py` verlangt hätte, die erst nach einem tragenden Pilot gerechtfertigt ist.
- 2026-11-10. Hinweis auf den Experimentcharakter in Viewer und README
  - Entschieden: Der Hinweis steht als ruhiger Textabsatz über dem Katalog, ohne Kasten und ohne Dialog, im README als Absatz nach Titel und Unterzeile. Der Stand im README folgt [[project]]: überwiegend ungeprüfte Modelltranskription, ein kleiner Teil agentisch oder menschlich geprüft, im Viewer je Objekt sichtbar.
- 2026-11-10. Viewer auf dem Telefon, tote Diff-Reiter und lokale Schriften
  - Entschieden: Die Schriften liegen unter `docs/lib/fonts/`, die CSP erlaubt für Stile und Schriften nur noch die eigene Herkunft. Unter 600 Pixel bekommt die Navigation eine eigene Zeile, der Rücksprung „Katalog“ entfällt dort außerhalb des Viewers, weil der Titel bereits zum Katalog führt.
  - Korrigiert: Reiter im Skript angebunden, `resetDiffMode()` setzt auch die Kopfzeilen der Reiter zurück, Kartenraster und Ausblendregel repariert.
- 2026-11-10. Neulauf der unvollständigen Transkriptionen am Schlüssel gescheitert
  - Anlass: Entscheidung der Projektleitung, das Projekt ohne vollständigen Neulauf fertig auszuarbeiten und die unvollständigen Objekte agentisch nachzuziehen.
  - Entschieden: Kein weiterer Lauf ohne gültigen Schlüssel und ohne Freigabe des Aufrufumfangs. Die Code-Korrektur der Fehlerklassifikation steht als Aufgabe in [[plan]], weil der Auftrag keine Pipeline-Änderung umfasste.
- 2026-10-30. CER aus Korrekturen nach Quelle getrennt
  - Entschieden: Die CER aus Korrekturen wird je Quelle aus `edit_history.source` berichtet (human, agent, mixed, unknown) und nie zusammengelegt. `PAPER.md` und `PAPER-FINDINGS.md` bleiben nach `CLAUDE.md` eingefroren, die Korrektur steht als Hinweis in `paper/README.md`.
  - Korrigiert: Neulauf 2026-10-30 ergibt 0,948 Prozent für agentisch korrigierte Seiten (56 Seiten, 40 Objekte) und 11,875 Prozent für menschlich korrigierte Seiten (34 Seiten, 23 Objekte). Die Bezeichnung „menschliche Korrekturen“ für den Agentenwert ist in `reports/cer-baseline-report-2026-04-02.md` berichtigt, die Objektzahl in [[governance]] verweist auf den Katalog als Quelle.
- 2026-10-28. verdichtet Journal
  - Korrigiert: Die Regel, vergangene Journaleinträge nicht umzuschreiben (`CLAUDE.md`, [[governance]], [[INDEX]], Eintrag vom 2026-10-28 zur Vereinheitlichung), gilt jetzt mit der Ausnahme der Verdichtung nach der Vorlage. Der frühere Wortlaut steht unverändert in `3d7f216`.
- 2026-10-28. Vereinheitlichung nach Promptotyping-Vorlagen
  - Entschieden: Die Dokumente folgen dem Naming Contract der Konvention. Jedes umbenannte oder aufgegangene Dokument führt seinen früheren Namen unter `aliases:`, sodass `build_knowledge()` alte Wikilinks und `docs/app.js` alte Lesezeichen umleiten. `review-findings.md` und die beiden Integrationsdokumente behalten ihren Zuschnitt. Vor dem Löschen eines aufgegangenen Dokuments wurde eine Deckungsliste gegen die Zieldokumente geprüft.
- 2026-10-28. Kuratierung für die Fallstudie im Promptotyping-Paper
  - Entschieden: Inhaltliches wird vollständig korrigiert, Form nur dort, wo sie Lesenden von außen den Zugang erschwert. Reviews, Evaluationen und datierte Befunde bleiben als Beleg stehen. Die Modellangaben folgen den Co-Authored-By-Trailern. Personennamen Dritter in Wissensdokumenten und Berichten werden durch Rolle und Institution ersetzt, Git-Metadaten, Forschungsdaten und die Autorenzeilen unter `paper/drafts/` bleiben unberührt.
- Belege. `3992555`, `bd532e8`, `3110115`, `3d7f216`, `6f06c8e`, `5012d84`, `0a38677`, `91373bd`, `9cc5b97`, `6ff5c88`, `9c5b836`, `2641b28`, `0cb9625`, `44cb5b0`, `52b6377`, `ca1ebf6`, `d03a285`. Wortlaut im [[journal-archive]].

### 2026-07-27–2026-10-19 Reviewrunden und Totalausfälle

- Befund. Das Gegenlesen am Faksimile zeigte Fehlerarten, die kein Signal auslöst, und Objekte ohne Text ([[evaluation-results]] §9, `reports/pipeline-totalausfaelle.md`).
- 2026-09-25. Totalausfälle: Salvage und Scans hinter Chunk-Platzhaltern
  - Korrigiert: „Die Liste war nicht geschlossen.“ Der Eintrag vom 2026-08-26 hielt die Liste der Totalausfälle für geschlossen. Die Platzhalter, die der Chunk-Modus für fehlgeschlagene Chunks einsetzt, klassifizierte `_classify_page()` jedoch als `blank`, sodass 33 weitere Objekte mit 1.373 Scans, fast alle Werke, als Objekte mit vielen Leerseiten statt als unvollständig im Katalog standen. Gültig ist `quality_signals` v1.7 mit dem Feld `transcription_status` (`complete`, `partial`, `failed`), beschrieben in [[transcription-verification]].
  - Entschieden: Ein geretteter Teil trägt `result.salvage` und `confidence: low` und löst im Live-Lauf trotzdem den Retry aus. Nur die betroffenen Objekte wurden neu berechnet, weil ein vollständiger Backfill die Signale approbierter Objekte verändert hätte, deren Text nach Korrekturen nicht mehr zu den Signalen passt. Verworfen: ein engeres `max_output_tokens`, weil die Schleifen ohnehin am Ausgabelimit enden und echte Zeitungsseiten nahe daran liegen. Exporte nur auf einem Rechner mit Backup, weil ohne Backup still Felder aus `metadata.json` wegfallen.
- 2026-08-26. Review-Session: 34 Totalausfälle erhoben, Viewer nachgezogen
  - Entschieden: Objekt- und Seitennavigation werden optisch getrennt, weil sie sich bisher nur durch das Pfeilzeichen unterschieden. Die Editionsrichtlinien kommen als Panel „§ Richtlinien“ an den Ort der Arbeit, mit einer Markup-Leiste im Edit-Modus. Die Leiste schreibt nicht selbst durch, damit nicht jeder Klick ins Pipeline-JSON geht.
- 2026-08-21. Proto-Edition-Manuskript als Forschungsartefakt eingeordnet
  - Entschieden: Das im Juli 2026 abgeschlossene Manuskript wird nicht eingereicht. `paper/` bleibt als datierter Forschungsstand mit Evidenzbasis erhalten und bildet keine Publikationspipeline mehr ab.
- 2026-07-31. Wissensbasis nachträglich an der Konvention ausgerichtet
  - Entschieden: Die Ausrichtung geschah ausdrücklich post hoc. Die Evidenzzitate des Papers zeigen auf den Stand davor, `eb632d1`, und bleiben dort gültig. Die Runde setzte Metadaten nach und änderte keinen Inhalt und keinen Dateinamen. `created` und `updated` blieben unangetastet, weil die Korrektur `e67dc22` die handgesetzten Entstehungsdaten bewusst gegen die Git-Daten stehen ließ. `generated-with` steht nur, wo die Git-Historie ein einziges Modell über die ganze Dateigeschichte ausweist, weil ein berührender Commit keine Erzeugung belegt. Dokumente ohne passende Vorlage bleiben freihändig mit Begründung im Index, weil eine begründete Lücke eine Entscheidung ist.
- 2026-07-30. Hygiene-Runde: Root konsolidiert, Index modernisiert, Trust-Modell belegt
  - Entschieden: Berichte und Manuskript ziehen nach `paper/` statt nach `docs/paper/`, weil `docs/` das GitHub-Pages-Root ist. `knowledge/dia-xai-integration.md` wird nach der Auflösung von EQUALIS am 2026-07-18 als Verhältnisbestimmung neu geschrieben, der historische Stand bleibt als eigener Abschnitt. Neue Tests prüfen Page-JSON gegen das Schema und die Übergänge der Vertrauensstufen, weil Page-JSON der Vertrag mit teiCrafter, PAGE XML und METS ist. Die Arbeit wurde auf parallele Commits in `origin/main` rebased.
- 2026-07-27. Katalog-Triage nach einzelnem Qualitätssignal
  - Entschieden: Ein Filter je Signal mit klickbaren Gründen in der Status-Spalte. Der Signalfilter setzt bewusst keinen impliziten Ungeprüft-Filter, damit ein Signal auch über geprüftem Bestand nachschlagbar bleibt.
- Belege. `624c6e0`, `a69b716`, `9c5b836`, `b1171f8`, `a693993`, `c49be4e`, `cc45c93`, `3e2c89b`, `eb632d1`, `e67dc22`, `11a9fc4`, `ac0e3db`, `cb22505`. Wortlaut im [[journal-archive]].

### 2026-06-08–2026-06-21 Bestand SZ-AAL, TEI-Export und Statusmodell

- Befund. Die Briefkonvolute SZ-AAL kamen als fünfte Sammlung hinzu, der TEI-Export und das heutige Statusmodell entstanden.
- 2026-06-21. AAL-Lebensdokumente L1–L13 und Branch-Sicherung nach main
  - Entschieden: Die PIDs werden über den `mods:title` aufgelöst. Die TEI wird aus der Katalog-TEI `SZDLEB.xml` übernommen statt generiert, damit GND, Provenienz und Maße erhalten bleiben, und die Sprache kommt aus dem Katalog statt aus dem Cirilo-METS. Auf die Frage des Operators, ob der Branch `chore/frontmatter-migration` getrennt bleibt, entschied die Agent-Session in der Editionsphilologie-Persona, ihn abzuschließen und per Fast-Forward nach main zu bringen. Gründe waren, dass das Betriebsmodell der Leitstelle keine getrennten Feature-Branches vorhält, die Arbeit reversibel war und nichts genuin Neues öffentlich wurde. Die Entscheidung ist revidierbar.
- 2026-06-11. AAL B3-Nachzug: Re-Export, Ingest, Onboarding, Request-Timeout
  - Entschieden: Client-Timeout und retrybare `timeout`/`deadline`-Fehler in `_call_api`. Die Sprache wird weiterhin nicht aus dem METS übernommen, die Anreicherung aus dem Katalog bleibt ein eigener Strang. Die Korrekturmeldung an die Erschließung ging mit der Kontrollliste hinaus.
- 2026-06-10. Session 26 (Nachtrag 3): Agent-Triage und Signal v1.6 für Umschlagseiten
  - Entschieden: `quality_signals` v1.6 nimmt Umschlagseiten über `_is_envelope()` von der Längenanomalie aus. Die Runaway-Objekte laufen seitenweise neu, weil Einzelseiten-Verarbeitung die Schleife zuverlässig bricht. Die Fehler in `o_szd.3375` korrigierte ein Agent mit `edit_history` und Roh-Output in `transcription_llm`. Operator-Regel ab diesem Tag: Subagenten laufen mit Modell-Override auf Opus oder Sonnet.
  - Korrigiert: Die Bezeichnung v1.6 trug im Eintrag zu Session 21 (2026-04-03) schon die Precision-Evaluation. Im Code (`pipeline/quality_signals.py`) bezeichnet v1.6 die Umschlag-Ausnahme.
- 2026-06-10. Session 26: Statusmodell mit drei Stufen und zwei Datenströme je Seite
  - Entschieden: Operator-Entscheidung, das Statusmodell der Anzeige auf drei Stufen zu vereinfachen. Mensch-geprüft gilt als verifiziert und Ground-Truth-fähig und ersetzt Geprüft und Verifiziert, Agent-geprüft ersetzt Auto-geprüft, „Review nötig“ ist nur noch Triage-Hinweis innerhalb von Ungeprüft. Die gespeicherten Werte bleiben unverändert. Operator: „Tabelle nicht klickbar machen“, das klickbare Signatur-Präfix entfällt. Operator-Regel: Code-Kommentare englisch und kompakt. Operator-Entscheidung zum Datenstrom-Modell: Jede Seite führt `transcription` als Arbeitsfassung und `transcription_llm` als unveränderlichen Roh-Output, gesetzt beim ersten Edit in `serve.py` und `import_reviews.py`. Damit ist jede menschliche Korrektur eine CER-Messung gegen den Roh-Output.
- 2026-06-10. Session 26: AAL-Batch abgeschlossen, Katalog-Filter als Registry
  - Entschieden: Die Katalog-Filter werden als deklaratives Registry (`FILTER_DEFS`) geführt, ein neuer Filter ist ein Registry-Eintrag (Operator-Auftrag). Bestandseinheiten leitet die Pipeline aus der Signatur ab (`derive_unit()`). Die Einheitsbegriffe sind Arbeitsbegriffe, deren offizielle Bezeichnung über die Korrekturmeldung an die Erschließung geklärt wird. Die Sammlungs-Integration wurde nach Operator-Freigabe gepusht.
- 2026-06-10. Autographen (SZ-AAL): GAMS-Verifikation und fünfte Sammlung
  - Entschieden: Die Sprache wird nicht in `metadata.json` und TEI übernommen, das LLM erkennt sie selbst, `mets.xml` bleibt als Beleg. Die Sammlung `autographen` steht in `COLLECTIONS` am Ende, weil die Reihenfolge den Tie-Break bestimmt.
- 2026-06-09. Session 25b: A/B/C-Transkriptions-Experiment (Vision-Auswertung)
  - Entschieden: Empfehlung für den Produktivlauf `gemini-3-flash` als Basismodell mit `uncertain_words`, reines Typoskript könnte bei Flash Lite bleiben. Verworfen: V2, „netto negativ/gefaehrlich“ wegen belegter Prior-Leckage. Feine Paläografie auf Wortebene bleibt der Fachperson.
  - Korrigiert: Die Empfehlung wurde nie umgesetzt und nie verworfen (Eintrag vom 2026-10-28). Sie steht als offene Entscheidung in [[plan]].
- 2026-06-09. Session 25: AAL-Lieferung, GAMS-Ingest-Vorbereitung, lokale Faksimiles
  - Entschieden: Noch nicht ingestierte Objekte erscheinen als Platzhalter mit Ingest-Label, ihre Faksimiles liefert `serve.py` lokal und gegen Traversal geschützt aus. Ein kontrolliertes A/B/C-Experiment soll den besten Hebel bestimmen (Session 25b).
  - Korrigiert: Der Eintrag trug Entscheidungen und Statistik der Layout-Arbeit vom 2026-04-03. Sie stehen jetzt beim Eintrag „Session 24: Layout-Pipeline Refactoring“.
- 2026-06-08. Dedup: korrespondenzen-Discovery TEI-kanonisch
  - Entschieden: Die Discovery filtert TEI-kanonisch. Eine PID in einer TEI bestimmt die Sammlung, ein Orphan fällt an die erste Sammlung in `COLLECTIONS` mit Backup-Verzeichnis. Die verwaisten korrespondenzen-Ergebnisse wurden entfernt. Ein adversarischer Multi-Agent-Review fand keine funktionalen Bugs.
- 2026-06-08. TEI v2: Marker-Anreicherung erweitert und Coverage-Diagnose
  - Entschieden: Marker v2 bleibt line-lokal und fail-safe auf Literal. Stempel werden zu `<note>`, `[...]` mitten in der Zeile zu `<gap>`, mehrzeilige Spans bleiben bewusst literal. Notizen werden nur hinter `--carry-notes` mitgenommen und als maschinell und ungeprüft attribuiert, der Default bleibt byte-identisch.
  - Korrigiert: Nachtrag Marker v2.1 nach adversarischer Semantik-Prüfung durch drei Review-Agenten. Blocker war `{x}` → `<add>`, weil das LLM `{}` massenhaft als Wortsegmentierungs-Rauschen setzt und nur ein kleiner Teil echte Einfügungen sind. Ein konservativer Filter senkte `<add>` von 15.872 auf 3.013 und entfernte damit rund 12.900 falsche Editionsaussagen. Dazu entfielen Attribute, die das Protokoll nicht kodiert (`reason="illegible"` an `<unclear>`, `@rend` an `<del>`, `@place` an `<add>`), und Stempel wurden nach Protokoll differenziert. Wohlgeformtes TEI besagt nichts über die Richtigkeit seiner editorischen Aussagen.
- 2026-06-08. TEI-Export: Page-JSON → teiCrafter (deterministisch)
  - Entschieden: `pipeline/export_tei.py` ist ein Python-Port des teiCrafter-Referenzprototyps mit bit-identischer Ausgabe, ohne LLM. Die Marker-Anreicherung konvertiert in v1 nur das line-lokal Eindeutige, weil ein früherer Entwurf für die ganze Seite und alle Marker bei der adversarischen Prüfung unsicher war. Seiten-Notizen fallen per Default weg, weil sie CER-neutral sind, ihr nützlicher Teil schon in `page.type` steht und der Rest unzuverlässig ist.
- Belege. `f66a4e8`, `4b5d7f1`, `7bebfcd`, `8c35e4f`, `a96cd7f`, `09074ba`, `78fa30f`, `6098153`, `6d8a13d`, `cf8390a`, `f9f111b`, `05917a3`, `842d117`, `849ba88`, `8453ac6`, `766b30e`, `fb48ca0`, `50a9467`, `cb9cdd6`, `0fceaa4`, `cb5633f`. Wortlaut im [[journal-archive]].

### 2026-03-30–2026-04-15 Aufbau der Pipeline

- Befund. Prompt-System, Prüfverfahren, Viewer, Layoutanalyse und Exporte entstanden in den Sessions 1 bis 26.
- 2026-04-15. Session 26: Interface Documents-First und Paper-Claim-Traceability
  - Entschieden: Documents-First ist Leitprinzip, jede UI-Entscheidung prüft, ob sie die Dokumente aus dem Sichtfeld drängt. Das Workspace-Panel ist per Default eingeklappt, das Transparency-Panel zieht vom Katalog auf die Projektseite, das Journal erscheint als Link statt als Teaser. Export-Trigger gibt es nur als kopierbare Kommandos. Die GitHub-API ist die einzige externe Laufzeitabhängigkeit. Auf Wunsch der Projektleitung entfiel der Untertitel mit dem Verweis auf Vogeler 2025, weil Theorie ins Paper gehört.
  - Korrigiert: Chip und Progress Bar zählten verschieden, weil die Aggregation ein Objekt in mehreren Stufen zählte (`84a111c`).
- 2026-04-12. Session 25: METS-Export, JSON-Härtung, „An“-Halluzination
  - Entschieden: JSON-Reparatur, Extraktion des JSON-Objekts aus umgebendem Text und automatische Aufteilung fehlgeschlagener Chunks in kleinere Blöcke. Der Korrespondenz-Prompt verbietet ein ergänztes „An“ vor dem Empfänger. `export_mets.py` erzeugt METS mit MODS aus der TEI.
- 2026-04-03. Session 24: teiCrafter Pipeline-Modus und Page-JSON-Batch-Export
  - Entschieden: Die TEI-Erzeugung geschieht in teiCrafter. Der teiHeader entsteht deterministisch aus den Metadaten, die body-Grundstruktur aus den Regionstypen, Briefe bleiben ein einziges `div`, weil Umschlagadressen und Briefköpfe keine Kapitelgrenzen sind. Page-JSON dient als Fallback, solange `export_mets.py` fehlt. Nicht gemacht: RelaxNG-Validierung gegen das offizielle TEI-Schema, übernommen in [[plan]].
  - Korrigiert: Der Eintrag nannte `631931a` für den Page-JSON-Batch-Export. Der Hash ist in der Historie nicht auflösbar, der Export liegt in `45db71d`.
- 2026-04-03. Session 24: Layout-Pipeline Refactoring und stratifizierter Test
  - Entschieden: Merge und Verify der Layout-Analyse laufen in einem VLM-Call, weil der längere Prompt die Qualität nicht verschlechterte. Deterministische Post-Processing-Filter fangen systematische VLM-Schwächen günstig ab, Prompt-Regeln wirken davor. VLM-Nichtdeterminismus ist akzeptiert, Sachfotos statt Dokumenten blieben offen.
- 2026-04-03. Session 23: Stats-Dashboard als epistemische Infrastruktur, Page-JSON v0.2, METS als Zielformat
  - Entschieden: Das Dashboard verliert Sektionen, die nicht gegroundet sind. Der Donut der VLM-Konfidenz entfällt, weil High, Medium und Low nicht diskriminieren, das DWR-Histogramm wegen rho=0.05 und der Modellkonsensus, weil Agreement keine Korrektheit belegt. Jede Visualisierung nennt das erzeugende Skript. Page-JSON ist internes Arbeitsformat, METS/MODS mit PAGE XML das Archiv- und Austauschformat, weil GAMS mit METS arbeitet und kein eigenes Schema zu pflegen ist. Die Seiten-Bild-Synchronisation (`_fill_missing_pages()`) ist ein Pipeline-Schritt.
- 2026-04-03. Session 22: Badge-System und Header
  - Entschieden: „Ungeprüft“ ersetzt „LLM OK“, weil das Label sagt, was der Zustand ist. Die VLM-Konfidenz verschwindet aus der Qualitätsspalte, weil die eigene Evaluation sie als unzuverlässig zeigt. Icons entfallen. Die Badge-Farben wurden nach Berechnung der Kontrastverhältnisse auf WCAG AA nachgeschärft.
- 2026-04-03. Session 21: Scope-Bereinigung, GT-Review-Workflow, Signal-Precision
  - Entschieden: Prompt-Ablation, Nondeterminismus-Test, Provider-Vergleich und die TEI-Erzeugung fallen aus dem Projekt. `duplicate_pages` zählt nicht mehr zu `needs_review`. `gt_verified` wird als oberste Stufe implementiert, `/api/edit` sichert den Originaltext für die CER-Berechnung.
  - Korrigiert: Der Eintrag nannte die Precision-Evaluation „Quality-Signals v1.6“. Im Code heißt v1.6 die Umschlag-Ausnahme vom 2026-06-10. Der Eintrag trug außerdem Kontext und Statistik von Session 20b.
- 2026-04-02. Session 20b: Korrespondenzen-Massenbatch
  - Entschieden: try/except mit Logging, der Batch läuft über Einzelfehler hinweg.
- 2026-04-02. Session 20: Edit-Tracking, Agent-Verifikation, Phase A Truncation-Fix
  - Korrigiert: Phase A fand die Ursache der Truncation. Zuerst dem Chunking zugeschrieben, war sie die Voreinstellung `--max-images 5` in `run_sample_batch.py`. `diagnose_truncation.py` bestimmte die betroffenen Objekte, die Voreinstellung steht auf 0, und `transcribe.py` speichert `metadata.input_image_count_total`.
  - Entschieden: `edit_history` auf Seitenebene hält jeden Originaltext vor einer Korrektur fest. Verworfen: DWR als Signal, weil es mit der Qualität nicht korreliert (rho=0.05, F1=0.20). Verworfen: Fraktur-Post-Processing zur Autokorrektur, weil es nur 38 % Precision erreicht. Es taugt allenfalls zum Flagging.
- 2026-04-02. Session 18: Agent-Verifikation als eigene Stufe, CER-Baseline
  - Entschieden: `agent_verified` wird eine eigene Review-Stufe zwischen menschlicher Freigabe und Ungeprüft, mit Prüfmodell und Fehlerzahl als Metadaten. Approve und Edit schreiben über die API statt nur in `localStorage`.
- 2026-04-02. Session 17: Chunking, Objekt-Prompts, Review-Server
  - Entschieden: Objekte über 20 Bilder werden in Chunks transkribiert und gemergt. Ein optionaler Objekt-Prompt überschreibt den Gruppen-Prompt. Strukturrekonstruktion gehört in Layout-Analyse und TEI-Export. Die Pipeline-JSONs sind die einzige Quelle der Wahrheit, `localStorage` ist keine Datenquelle, deshalb schreibt `serve.py` direkt.
- 2026-04-02. Sessions 15–16: Wissensbasis im Frontend und Review-Write-Back
  - Entschieden: Die Wissensdokumente werden zur Build-Zeit zu HTML gerendert und als eine `knowledge.json` ausgeliefert, damit die App ohne Laufzeitabhängigkeit auskommt und Wikilinks beim Build aufgelöst sind. `import_reviews.py` schreibt Frontend-Exporte zurück, der Review-Status wird dreistufig.
- 2026-04-02. Session 14: Modellkonsensus-Metriken v2 und GT-Pipeline
  - Entschieden: `word_overlap` als reihenfolgeunabhängige Metrik und eine vierstufige Klassifikation. Gemini Pro wird drittes GT-Modell statt Claude, weil kein Providerwechsel nötig ist. Der Pilot mit fünf Seiten entfällt, weil Konsensus-Validierung und GT-Pipeline seine Fragen beantworten. Die Bleed-Through-Regel steht im System-Prompt, damit der Text gar nicht erst entsteht.
  - Korrigiert: Session 7 hatte Claude Sonnet als zweites Modell vorgesehen.
- 2026-04-01. Session 13: Qualitätsinfrastruktur und Modellkonsensus statt manueller GT
  - Entschieden: Modellkonsensus mit drei Modellen statt manueller Ground Truth. DWR wird ergänzendes Signal. Pseudo-Perplexity wird verschoben, weil die Abhängigkeit zu schwer ist.
  - Korrigiert: Die Rolle des Modellkonsensus als GT-Ersatz gilt seit Session 23 und der Kuratierung vom 2026-10-28 nicht mehr.
- 2026-04-01. Sessions 11–12: Verification-by-Vision und DIA-XAI-Integration
  - Entschieden: Verification-by-Vision wird der stärkste Verifikationsansatz des Projekts. DIA-XAI wurde als Aggregator über EQUALIS konzipiert, ein Stand, den der Eintrag vom 2026-07-30 ablöst.
- 2026-04-01. Sessions 8–9: Selbstkritische Review der Wissensdokumente
  - Entschieden: Die Schwellen werden nach dem Pilot kalibriert, das Prompt-Experiment gewinnt an Gewicht.
- 2026-04-01. Session 7: Gruppenabdeckung 9/9
  - Entschieden: Gruppe G (Konvolut) wird nachgereicht. Pilot vor vollem GT-Sample, `quality_signals` sofort, Cross-Model mit Agreement zuerst und Claude Sonnet als zweites Modell (korrigiert in Session 14).
- 2026-04-01. Session 6: Single-Page-App und Verifikationskonzept
  - Entschieden: Das Frontend wird eine Single-Page-App mit getrenntem Katalog und nachgeladenen Sammlungsdaten im SZD-Design-System. Das Verifikationskonzept arbeitet mit drei Ebenen (Marker, Selbsteinschätzung, Textstatistik). `Plan.md` wird einzige Wahrheitsquelle für den Projektstand.
- 2026-03-31. Sessions 4–5: gemeinsame Konfiguration und Batch-CLI
  - Entschieden: Eine gemeinsame `config.py` beseitigt Drift zwischen Skripten. `resolve_group()` prüft die Klassifikation vor dem Objekttyp. ASCII-Ausgaben vermeiden Encoding-Fehler unter Windows.
- 2026-03-30. Sessions 2–3: TEI-Analyse, Prompt-Schichten, Gruppen
  - Entschieden: Ein dreischichtiges Prompt-System aus System-Prompt, Gruppen-Prompt und Objekt-Kontext aus der TEI. Die Gruppen A–E entstehen aus der Sammlungsanalyse, F, H und I folgen in Session 3. Gruppe G wird aufgeschoben, weil zu wenige und zu heterogene Objekte vorliegen. Zeitungsausschnitte brauchen einen eigenen Fraktur-Prompt.
- 2026-03-30. Session 1: Projektplanung
  - Entschieden: Gemini 3.1 Flash-Lite transkribiert, weil es günstig ist (0,25 USD je 1M Input-Token), schnell, mit 1M-Token-Kontext und multimodal, und einen Kosten-Qualitäts-Vergleich zwischen Providern erlaubt. Konfidenz ist kategorial statt numerisch, weil LLMs Qualität nach der Erfahrung aus coOCR HTR nicht zuverlässig numerisch einschätzen.
- Belege. `84a111c`, `47a0a01`, `1c89a85`, `0c351d9`, `7d63735`, `ae8e98e`, `dd72e76`, `80f2b9a`, `e4e9ce5`, `ef699fd`, `157397c`, `45db71d`, `d99a31c`, `5455b23`, `b24a878`, `3ebe908`, `f3d498e`, `09ee835`, `eee8460`, `15a4522`, `789bc57`, `52b8090`, `dcfaa23`, `bd532e8`, `fff0b5b`, `a1f7f46`, `791806b`, `0c5cd1c`, `fedf172`, `ed43661`, `8925a2f`, `f1c6702`, `74c8d2b`, `d063211`, `3486d89`, `32ae27f`, `e2a0b98`, `823717c`, `e7f0238`, `0580133`, `f2a1276`, `19d4177`, `56f249c`, `8cc9302`, `10a48d1`, `0a89a9a`, `7c80df3`, `1a092c5`, `9b8be4c`, `2d216be`, `c45af9e`, `cd5f042`, `2cea998`, `0152bae`, `a6ecdaf`, `4052532`, `913fb40`, `a8bb225`, `0b6ac2c`, `e4b9fca`. Wortlaut im [[journal-archive]].
