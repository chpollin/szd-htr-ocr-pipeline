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
  version: 0.6
  url: "https://dhcraft.org/Promptotyping/promptotyping-document/journal"
  alias: "https://dhcraft.org/Promptotyping/#promptotyping-document-journal"
status: active
language: de
created: 2026-03-30
updated: 2026-12-25
authors: [Christopher Pollin]
related:
  - "[[plan]]"
  - "[[specification]]"
  - "[[transcription-verification]]"
---

# Journal

## Open

Die Übergaben mit Beispielen und Empfehlung stehen in `reports/uebergabe-2026-12-25.md`, die angenommene Arbeit in [[plan]].

- Fachredaktion. Bei der Volpone-Notiz die Zuordnung zur Zeile „Okt 37“ und die Lesung der Währungszeichen an Bild 1 prüfen. Bild 3 zeigt dieselbe Seite mit Farbkarte. Die Katalogbeziehung zwischen 1338 und 1475 bleibt bis zur Prüfung der Ingest-Geschichte offen. Belege in [[evaluation-results]] §9.8.
- Katalogredaktion. Bei 878, 883 und 1757 die abweichenden Verweise auf den Aufbewahrungsort anhand von `authority-check-v2.json` und SZDSTA.1 prüfen. Für die Bildpositionen gilt die Bildlektüre ab candidate-v7. Die Zuordnung von SZDAUT bleibt offen. Die gemeinsame Edition braucht noch das verbindliche Projektprofil und eine fachliche Prüfung der einzelnen Stücke.
- Projekt-Reviewer:in. Bei 2213, 2217, 2264 und 2322 am Bild prüfen, ob jeder Text beim richtigen Scan steht ([[evaluation-results]] §9.9).
- Projekt-Reviewer:in. Drei editorische Entscheidungen zu Abbildungen, Text am Bildrand und Umstellungen, dazu Stempel und Randnotizen.
- Projektleitung. Modellwahl, Schlüssel und Kostenfreigabe für den Neulauf ([[plan]] 4b), Tag, Release und Zenodo, Kommentare zu den Issues 1 und 2.

## Einträge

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

### 2026-12-23 Dokumentation am Code geprüft

- Anlass. Kuratierung von README, Anweisungsdatei und Wissensbasis gegen den Stand von Code und Daten.
- Befund. Die README beschrieb eine frühere Oberfläche und eine Serverprüfung, die der Viewer nicht vornimmt. Das Review-Modell stand in zwei Dokumenten, eines ohne den Vermerk `reviewer_recorded`. Der Plan führte `gt_verified` als unbelegt, zwei Objekte haben den Status.
- Befund. Das Schema `page-json-v0.2.json` lässt `gt_verified` nicht zu, ein neuer Export dieser Objekte fiele durch die Schemaprüfung ([[plan]]).
- Entschieden. Das Review-Modell steht nur in [[specification]], [[transcription-verification]] nennt die Folgen für die Verfahren.
- Korrigiert. README und [[architecture]] nennen, dass das voreingestellte Transkriptionsmodell abgeschaltet ist. Der PAGE-XML-Import in [[page-json-architecture]] ist als nicht umgesetzt bezeichnet, die Layout-Verifikation in [[layout-analysis-architecture]] als Teil des kombinierten Aufrufs.
- Geändert. `pipeline/README.md` nennt alle Skripte und verweist für die TEI-Arbeitsfassung auf [[tei-working-edition]]. `docs/data/about.json` ist aus der README neu gebaut.
- Beleg. `docs/app.js`, `pipeline/serve.py`, `pipeline/layout_analysis.py`, `docs/catalog.json`, `tests/test_about_page.py`.

### 2026-12-23 Weiterkorrigieren nach dem Neuladen ohne neuen Aufbau

- Anlass. Entscheidung der Projektleitung zu einem Befund des vorigen Eintrags. Nach einem Neuladen lehnte `serve.py` weitere Korrekturen an einem schon bearbeiteten Objekt ab, bis `build_viewer_data.py` gelaufen war, weil der Viewer den Prüfzeitpunkt nur aus den gebauten Daten kannte.
- Geändert. `serve.py` liefert unter `/api/object` Text und Prüfstand eines Objekts aus `results/`. Der Viewer übernimmt beides beim Öffnen, wenn er lokal läuft. Die öffentliche Ansicht stellt diese Anfrage nicht.
- Entschieden. Eine nicht gespeicherte Fassung im Browser behält den Prüfzeitpunkt, zu dem sie entstand. Sonst würde sie nach dem Neuladen eine fremde Änderung überschreiben. Sie bleibt abgelehnt, bis sie mit „Seite“ zurückgesetzt ist.
- Korrigiert. Wer eine gespeicherte Korrektur auf den zuerst geladenen Text zurücksetzte, sah sie zurückgesetzt, gespeichert wurde das nicht. Eine Suche, die während des Ladens getippt wurde, ging verloren.
- Beleg. `tests/test_viewer_browser.py` prüft Korrigieren, Neuladen und erneutes Korrigieren sowie die Ablehnung nach einer fremden Änderung.

### 2026-12-23 Prüflücken bei Seitenzuordnung, Freigabestatus und Prüfwerkzeug geschlossen

- Anlass. Eine unabhängige Prüfung setzte 15 Fehler in den Code. Der Pflichtlauf bemerkte zwei davon verlässlich.
- Befund. Die Tests verglichen die Viewer-Daten nicht mit den Ergebnissen und bedienten das Prüfwerkzeug nicht. Vier Testdateien unter `pipeline/` enthielten keine pytest-Funktion und liefen im Pflichtlauf nicht mit.
- Befund. Der Test zu den lokalen Scans tippte die Suche ein, bevor der Katalog geladen war. `docs/app.js` setzt das Suchfeld danach zurück, deshalb schlug der Test unter Last fehl.
- Korrigiert. `import_reviews.py` ordnete Korrekturen über die Seitennummer zu und schrieb bei doppelter Nummer in die letzte Seite. Es verwendet jetzt die Zuordnung von `serve.py` und lehnt mehrdeutige Exporte ab.
- Korrigiert. Nach der ersten Korrektur an einem Objekt ohne `review` merkte sich der Viewer den neuen Zeitstempel nicht. Jede weitere Korrektur in derselben Sitzung wurde als Konflikt (409) abgewiesen und nicht gespeichert.
- Geändert. Neu sind `tests/test_viewer_data.py`, `tests/test_page_assignment.py`, weitere Fälle in `tests/test_viewer_browser.py` und `.github/workflows/tests.yml`. Transkriptionen, Freigaben und Viewer-Daten sind unverändert.
- Belege. Jeder gesetzte Fehler und beide Korrekturen lassen ohne den richtigen Code einen Test fehlschlagen. Ein neuer Aufbau der Viewer-Daten stimmt mit den veröffentlichten überein.

### 2026-12-23 Vier Anzeigefehler der öffentlichen Ansicht behoben

- Anlass. Eine Evaluation der veröffentlichten Seite.
- Befund. Auf einem Telefon lagen vier der sechs Bildwerkzeuge ganz oder teilweise außerhalb des Bildschirms. Das Statusdiagramm zählte Objekte mit Qualitätssignalen unter „Zuerst sichten“ auch dann, wenn sie schon geprüft oder freigegeben waren, und kam so auf mehr Teile als Objekte. Eine unbekannte Objektadresse ersetzte die Leseflächen durch die Fehlermeldung, sodass der Titel des vorigen Objekts stehen blieb und danach bis zum Neuladen kein Objekt mehr angezeigt wurde.
- Befund. `o:szd.99001` bis `o:szd.99005` verweisen auf `/local-image/`, und zu `o:szd.3034` antwortet GAMS mit 404. Die Daten sind unverändert.
- Geändert. `docs/app.js` und `docs/app.css`. „Zuerst sichten“ zählt im Diagramm wie der Filter im Katalog. Die Bildwerkzeuge stehen auf schmalen Bildschirmen in einer eigenen Zeile. Die Regel für fehlende Objekte und Faksimiles steht in [[specification]], Viewer und Bearbeitung.
- Nachgebessert nach einer unabhängigen Gegenprüfung. Das Diagramm nennt seine beiden Teile „Ungeprüft, ohne Signal“ und „Ungeprüft, zuerst sichten“, weil „Ungeprüft“ im Katalog beide umfasst. Der Hinweis bei einem nicht geladenen Bild behauptet nicht mehr, dass es kein Faksimile gibt. Der Katalog fragt lokale Scans öffentlich nicht mehr an.
- Beleg. `tests/test_viewer_browser.py` schlägt mit dem vorigen Stand in allen Fällen fehl. Geprüft in Chromium bei 1440, 1280, 390 und 360 px Breite. Der Test braucht Playwright mit Chromium und wird sonst übersprungen.

### 2026-12-22 Freigaben ohne festgehaltene Prüfende gekennzeichnet

- Anlass. Bei einem Teil der frühen Freigaben belegt der gespeicherte Name nicht, wer geprüft hat, weil der Viewer bis `4c81570` einen festen Namen einsetzte.
- Entschieden. Die Projektleitung lässt die betroffenen Freigaben mit „Freigegeben, Prüfende:r nicht festgehalten“ kennzeichnen, auch in der öffentlichen Ansicht. Status, Text und Zeitpunkt bleiben.
- Geändert. `reviewer_recorded: false` in 21 Ergebnisdateien und in den zugehörigen `_page.json`, soweit diese die Freigabe schon führen. Viewer, Zählung, Schema, `serve.py`, `import_reviews.py`, `report_cer_confirmed.py`, `audit_scan_inventory.py`, `freeze_confirmed_reference.py` und `export_tei.py` lesen den Vermerk. Regel in [[specification]], Review-Modell.
- Korrigiert. Der Viewer zählte Objekte mit `review.status` `gt_verified` nicht als Mensch-geprüft. Betroffen waren 2220 und 3202.
- Belege. Seitentexte und übrige Felder sind gegen `a0a19fa` unverändert. Die CER wird jetzt über 42 statt 63 Objekte gerechnet. `tests/test_trust_tiers.py` prüft, dass der Vermerk nur bei genanntem Namen entfällt.

### 2026-12-22 Page-JSON approbierter Objekte älter als die Korrekturen

- Befund. Der Seitentext in `_page.json` weicht bei 26 approbierten Objekten mit korrigierten Seiten von der Ergebnisdatei ab, bei `o:szd.316` auf den Seiten 3, 5, 21, 24 und 32. Die Viewer-Daten von `o:szd.316` sind aktuell. METS und TEI wurden nicht verglichen.
- Geändert. [[plan]] führt den neuen Export als offene Aufgabe. [[transcription-guidelines]] §8 Nr. 5 nennt die offene Kennzeichnung von Bildbeschreibungen des LLM.
- Beleg. Seitenweiser Textvergleich zwischen `results/**/o_szd.*.json` mit `review.status` `approved` und der zugehörigen `_page.json`, Leerraum normalisiert.

### 2026-12-17 Konvertervertrag aus teiCrafter übernommen

- Anlass. teiCrafter ist seit Version 0.2.0 ein Editorkern und räumt die Dokumente der früheren Anwendung auf. Der Vertrag für `export_tei.py` lag noch dort.
- Geändert. [[converter-reference]] liegt jetzt hier, inhaltlich unverändert. [[teicrafter-integration]], `export_tei.py` und der Index verweisen darauf. `check_review_editor.mjs` und `freeze_tei_inputs.py` lesen den Editor unter seinen neuen Pfaden `docs/core/` und `docs/edition/`.
- Beleg. `test_export_tei.py` bestanden, die Browserprüfung an candidate-v12 lief durch alle ausgewählten Stücke.

### 2026-12-17 Wissensbasis geteilt und aus der Webansicht genommen

- Anlass. Kuration vor dem Push der seit dem 11. Dezember lokalen Commits.
- Entschieden. Die Webansicht zeigt nur noch die README als Projektseite, weil Arbeitsstände und interne Notizen nicht als Webseiten ausgeliefert werden sollen. Die Dokumente bleiben im öffentlichen Repository lesbar und sind dort verlinkt.
- Geändert. [[transcription-verification]] enthält nur noch Verfahren, [[evaluation-results]] die Ergebnisse mit §9 und §10, [[tei-working-edition]] die TEI-Arbeitsfassung. Frühere Journaleinträge nennen für alle drei noch das alte Dokument. [[plan]] führt nur offene Aufgaben. `build_about()` ersetzt `build_knowledge()`, `docs/data/about.json` ersetzt `knowledge.json`.
- Entschieden. Die wörtliche Antragspassage in [[dia-xai-integration]] §2 ist nach Entscheidung der Projektleitung durch eine eigene Beschreibung ersetzt.

### 2026-12-17 Reichweite der menschlichen Prüfungen ausgewertet

- Anlass. Die Projektleitung fragte, was die Projekt-Reviewer:in bearbeitet hat und ob daraus eine CER folgt.
- Befund. Die Korrekturrate über ihre Objekte ist durch unveränderte Drucke nach unten und bei den Masereel-Briefen durch nachgetragene Stempel nach oben verschoben. Für Zweigs Handschrift benennt sie selbst Lesegrenzen.
- Entschieden. Eine blinde Vergleichstranskription von 10 bis 15 Seiten in Zweigs Handschrift war zunächst vorgesehen und wurde am selben Tag verworfen, weil dafür niemand zur Verfügung steht. Berichtet wird die CER gegen die menschlich korrigierte Referenz der Projekt-Reviewer:in, als vermutliche Untergrenze.
- Geändert. [[transcription-verification]] (neuer Abschnitt), [[governance]] §6, [[specification]], [[plan]], README.

### 2026-12-17 Neulauf zurückgestellt, Reichweite der CER geklärt

- Anlass. Die Projektleitung fragte nach Umfang und Modell eines Neulaufs und danach, ob es eine echte CER gibt.
- Befund. Eine CER gibt es gegen menschlich korrigierte Texte, eine davon unabhängige nicht. Alle 18 GT-Entwürfe tragen `expert_verified=false`. `report_cer_confirmed.py` ergibt am heutigen Stand 0,64 Prozent über 63 menschlich bestätigte Objekte, Korrespondenzen 2,27 Prozent. Die Prüfenden sahen die Modellfassung vor dem Bild, die Auswahl ist keine Stichprobe, und übersehene Modellfehler zählen als richtig. Vermutlich liegt die tatsächliche Fehlerrate deshalb höher.
- Befund zum Neulauf. Die Nachzählung ergibt mehr ungelesene Scans als im Plan stand. Das bisherige Transkriptionsmodell ist nach der Anbieterdokumentation (https://aistudio.google.com/docs/deprecations, Zugriff 2026-12-17) abgeschaltet.
- Entschieden. Der Neulauf ist zurückgestellt. `gemini-4-hydrogen` ist als Modell vorgeschlagen, die Wahl fällt erst vor einem Lauf.
- Geändert. [[plan]], [[journal]], `docs/data/knowledge.json`.

### 2026-12-16 Offline-Bugfix-Paket: API-Fehlerklassifikation, Seitenadressierung und Review-Schutz

- Anlass. Offene technische Befunde aus [[plan]], [[data]] §9 und `reports/issue-review-fehlersammlung.md` (Befunde 1, 7, 8) ohne Live-API-Aufrufe beheben.
- Befund. `_call_api()` traf mit der Teilzeichenkette `rate` auf `generateContent` und wiederholte 401/403/400-Fehler als Rate Limit. Der Viewer adressierte bearbeitete Seiten mit dem gefilterten Index `currentPage + 1` statt über die Position in `result.pages`, was bei doppelten Seitennummern (`o_szd.351`) und `color_chart`-Seiten falsche Seiten traf. `serve.py` ließ Freigaben/Edits auf leeren `result.pages` zu, überschrieb veraltete Stände ohne Konfliktprüfung, ersetzte `edited_pages` und übrige Review-Felder und verschluckte Speicherfehler im Frontend.
- Entschieden und korrigiert. `_is_retryable_api_error()` in `pipeline/transcribe.py` trennt transiente Fehler (`429`, `503`, `504`, `resource_exhausted`, `rate limit`, `quota`, `timeout`, `deadline`, `unavailable`) von nicht wiederholbaren Client-/Auth-Fehlern (`400`, `401`, `403`, `404`). `pipeline/build_viewer_data.py` ergänzt die einsbasierte `page_position` je realer Seite sowie `hasTranscribedPages` je Objekt. `pipeline/serve.py` löst zuerst über `page_position` auf (Fallback auf eindeutiges `page`, HTTP 409 bei Mehrdeutigkeit), sperrt Objekte mit leerem `result.pages` (HTTP 400), prüft `expected_reviewed_at` (HTTP 409), vereinigt `edited_pages`, protokolliert Notizänderungen nur bei tatsächlicher Änderung und erhält übrige Review-Felder ohne Neuberechnung von `quality_signals`. `docs/app.js` sendet `page_position` und `expected_reviewed_at`, sperrt Edit/Approve/GT-Verify ohne transkribierte Seiten und meldet Konflikte und Speicherfehler per Toast.
- Geändert. `pipeline/transcribe.py`, `pipeline/build_viewer_data.py`, `pipeline/serve.py`, `docs/app.js`, `docs/data/`, `tests/test_call_api_errors.py`, `tests/test_mojibake.py`, `tests/test_trust_tiers.py`, [[plan]], [[journal]].
- Belege. `python -m pytest tests/ pipeline/ -q` (einschließlich Offline-Mocks für `_call_api()`, Regressionstests für `page_position`/Konflikte/Leerseiten und UTF-8-Mojibake-Guard über `results/`), `node --check docs/app.js`, Neuaufbau via `python pipeline/build_viewer_data.py`.

### 2026-12-12 Dokumentationsabgleich nach v13

- Anlass und Befund. Der Abgleich mit dem lokalen Code und den Ergebnisdateien zeigt unterschiedliche Prüfstände. Alle 18 GT-Entwürfe enthalten `expert_verified=false`. Bei 2220 und 3202 steht `gt_verified` in den Primärdateien. Für 2220 enthält Page-JSON noch `agent_verified`, für 3202 fehlt diese Datei.
- Korrigiert. [[data]] trennt Backup und Bildprüfung und beschreibt das Risiko der doppelten Seitennummer bei 351. [[specification]] und [[page-json-architecture]] unterscheiden den implementierten Export vom Zielmapping. Der betroffene Speicherpfad wurde nur gelesen. [[review-findings]] B-07 unterscheidet den inzwischen vorhandenen Bildplatzhalter von der fehlenden Lesung. [[governance]] trennt wörtlich erhaltene Marker von ihrer TEI-Auszeichnung.
- Belege. Ausgangsstand 4e7d4e8, `pipeline/serve.py`, `pipeline/export_pagexml.py`, `pipeline/export_mets.py` und `results/groundtruth/`. Der Forschungsstand bleibt v13.

### 2026-12-12 Bildklassifikation, candidate-v13

- Anlass. Vor weiteren Lesungen prüfen, welche Bilder eigene Schrift zeigen. Basis e65b72dc, lokaler Nachfolger deafb017.
- Befund. In 939 zeigen 131 Aufnahmen Typoskript und 84 Handschrift. Auf 130 scheint Maschinenschrift durch, 81 zeigen keine selbständige Beschriftung, eine ist eine Vergleichsaufnahme. Unter den 99 Positionen mit älterem Parserfehler zeigen 51 eigene Schrift. Bei 213 beschrifteten Positionen fehlt noch die Lesung.
- Entschieden und korrigiert. Die Zettelrückseite bei 71/48 separat lesen und den Hintergrund nur einmal zählen. Bei 76 sieben Teillesungen statt der fehlerhaften Einfügungsketten. Keine pauschale Neutranskription.
- Geändert. Drei unabhängige Leser prüften Teilfolgen. 451 Positionen aus der v12-Auswahl erhielten eine Bildklassifikation. 9.633 bleiben dort offen, technische Ausfälle separat. Die fachliche Abnahme steht aus.
- Belege und Wiedereinstieg. [[tei-working-edition#Bildprüfung der Notizbücher und des Typoskripts]], lokal `candidate-v13/visual-review.json` und `scan-coverage.json`.

### 2026-12-12 Abgleich der Textzeugen, candidate-v12

- Anlass. Vor weiteren Lesungen prüfen, welche Texte bereits vorlagen und warum sie in v9 fehlten.
- Befund. Das Manifest e65b72dc verzeichnet dieselben 21.596 Bildpositionen wie v9. Unter den 10.278 markierten Positionen stieg die Zahl mit Text von 4 auf 126. Hinzu kamen 122 Positionen, davon 46 mit expliziter Restlücke. Außerhalb dieser Auswahl entfiel an 33 Positionen ein falsch zugeordneter oder doppelter Text. Insgesamt enthalten 11.348 Positionen in 2.452 TEIs Text. Vier Vergleichsaufnahmen haben weiterhin keinen eigenen Seitenwechsel.
- Entschieden. Nur lokal zugeordnete Lesungen verwenden und ältere Texte vollständig erhalten. Die Ursachen umfassen Bestandswechsel, Mehrfachaufnahmen, verschobene Seiten, Parserfehler und unvollständige Antworten. Die Differenz ist keine Zahl nachgewiesener Exportfehler.
- Korrigiert. Auf 268/315 ersetzt „erbärmlich“ ein getilgtes Wort vor „arm“. Die Zwischenfassung v10 wiederholte den Zusatz vor „brennenden Zorn“. Ungelesene Wörter bleiben offen. Bei 143/161–180 ist Formulardruck sichtbar. Daraus folgt kein Vertragsabschluss.
- Geändert. Drei unabhängige Leser prüften die Zuordnungen nach Objektgruppen. Die überarbeitete Fassung unterscheidet den Stand der Bildzuordnung von einer redaktionellen Freigabe. Die Originale blieben unverändert.
- Belege. SZD-HTR 68720c6 und Editor 3b9435c9, v9 7ad832c5, Textzeugen 10cb73c9. Wiedereinstieg in [[tei-working-edition#Abgleich der Textzeugen und Bildfolgen]] und lokal in `candidate-v12/witness-comparison.json`.

### 2026-12-12 Bildprüfung und Datumsabgleich, candidate-v9

- Manifest 7ad832c5, v7 als Basis. 2.443 der 2.574 TEIs haben mindestens ein Textzeichen. 11.259 Seiten haben Text. Bei 206 Dokumenten stehen noch explizite Lücken. Die 30 Editorproben, RNG, eingebettetes Schematron und lokale Strukturprüfungen bestanden. Keine redaktionelle Freigabe.
- Zwei Leserunden. Bei 843 wurde der maschinenschriftliche Brief gelesen, die Unterschrift bleibt offen. Bei 937 bleiben Teile verdeckt. Die Werklesungen betreffen 202, 209, 1877/85–86 sowie 939/3 und 7. Der vergrößerte Ausschnitt auf 939/3 zeigt „konrtollieren“. Der rote Längsstrich auf den beiden Typoskriptseiten ist sichtbar, seine Funktion ungeklärt. Für 1877/85 bleiben besonders die Eingriffe in der oberen Hälfte offen. Bei 86 stehen eigene Notizen auf der Rückseite.
- Die Folgen 179, 196, 197 und 198 haben getrennte Pfade und dieselben 15 Bildhashes. Von 198 wurden Lesungen für 179 und 196 auf 10–15 und für 197 nur auf 10 übernommen. Auf Bild 13 steht „de l’esprit“. V9 korrigiert zusätzlich die Durchscheinung bei 196/6 und belässt „touve“ auf 15. Überlagerte Zeichen sind unsicher. Objektidentität bleibt offen.
- `sent-controls.json` dokumentiert unter 1.452 Versandhandlungen 444 mit Adresse und 27 mit numerischer Stempelortangabe. Bei 388, 482, 617, 652 und 937 stehen verschieden genaue Sprachfassungen bereits in SZD-split 21da2ddb. Zuordnung über die jeweilige XML-ID. Die Abweichung ist kein gemessener KI-Effekt.
- In den v6-Gruppen ohne Text und mit Lücke oder leerer Seite bleiben 1.807 und 8.471 Positionen mit leerem Text, Lücke oder Teiltext ohne Bildurteil dieser Runde. Die 20 fehlenden und zwei beschädigten Dateien bleiben separat. Die übrigen dokumentierten Sichtungen sind keine vollständige Kollation. Einstieg in [[transcription-verification]] unter „Zweite Leserunde und Quellenkontrolle“.

### 2026-12-12 Bildlektüre in candidate-v7

Manifest c06f2d1b. 1546 und 1568 nennen dieselbe Adresse und unterschiedliche Schreibungen. Die GND-Kennung in beiden Katalogeinträgen entspricht SZDPER.435. Die Schreibungen bleiben erhalten. Bei 2664 sind beide Druckseiten mit Text belegt. Bei 3400 und 3401 sind die Handschriften nur auszugsweise gelesen. 137 Entwürfe haben weiterhin keinen Text. Alle 2.574 Strukturprüfungen und 20 Editorproben bestanden. Die Bildbefunde betreffen 90 Positionen, davon 60 in vier getrennten Objekten mit identischer Bildfolge. Acht weitere Bildpaare mit verschiedenen Dateihashes zeigen jeweils dasselbe Raster. Die verfügbaren Archivkopien lieferten keinen Ersatz für die 22 fehlenden oder beschädigten Positionen.

### 2026-12-12 M12-Fortsetzung, candidate-v6

- Anlass. Fehlende Aufnahmen, unlesbare Dateien und ausstehende Transkriptionen getrennt prüfen. Einstieg in [[transcription-verification]] unter „Fortsetzung mit candidate-v6“.
- Befund. Von 21.596 Bildpositionen haben 21.574 eine lokal dekodierbare Datei. Bei 231 ist Bild 96 über dieselbe PID und den Abgleich von 186 weiteren Positionen wiederhergestellt. Die Lücken 188 bis 192 bleiben. Gegenüber der früheren Liste kommen zwei unlesbare Dateien hinzu, 2233 Bild 3 und 2291 Bild 6. Ihre Ingest-Kopien sind bytegleich beschädigt. Bei 672 sind die Bilder von 517 wegen Signatur, Datum, Rollen und Katalogtitel als Vergleich vermerkt. Sie zählen nicht als eigene Aufnahmen.
- Korrigiert. Zwei Bildlesungen stützen die Textanfänge bei 2373, 2376, 2611 und 3450. Die restlichen Passagen sind offen. Bei 1475 folgt die Zahl der Oktoberzeile und die Farbaufnahme wiederholt den Text nicht. Eine unabhängige Gegenprüfung fand in v5 die fremde Objektkennung im Textkörper. V6 prüft die Übereinstimmung der Kennungen im gesamten Bestand.
- Grenzen. 142 Entwürfe haben noch keinen Text. Auf 1.872 Positionen der älteren Teilmenge ohne Text lieferte Tesseract 1.253 Ausgaben und 615 leere Ergebnisse. Eine Aufnahme war unlesbar, drei fehlten. Die Prüfung identischer Bilder ergibt 84 Lesungshinweise für 82 Positionen, davon 19 Platzhalter. Auf 311 Bild 17 liegt eine Farbkarte über dem Text. Die abweichenden Lesungen der Vergleichsobjekte bleiben getrennt.
- Geprüft. 2.574 Entwürfe, 21.592 Seitenwechsel, 15 Browserdurchläufe. 1.710 Verweise mit expliziter SZD-Registerkennung haben ein lokales Ziel. Für 738 davon fehlt eine direkte Namensübereinstimmung im verwendeten Vergleich. Auch übereinstimmende Zeichenfolgen belegen keine Identität. Die menschliche Prüfung bleibt offen.
- Belege. `szd-tei-review-20261212/candidate-v6/manifest.json` mit SHA-256 `4418d7da6eb27f93d0818208b2d9b9cc61b71da4dbb83046cea09c487e45759a`, daneben `open-positions.json`, `review.json`, `validation-v2.json`, `editor-check.json`, `overlaps.json`, `reading-leads.json` und `authority-check-v2.json`. Ursprungsprüfung in `candidate-v4/decode.json` und `ocr-leads-v1/inputs.json`.

### 2026-12-12 Projektinterne Kuration des Prüfstands

- Anlass. Die Bedeutung des Prüfstatus und der getrennten Bildbestände war für die Auswertung der Volpone-Notiz zu klären.
- Befund. Der Abgleich durch den Projektagenten bestätigt den früher dokumentierten Zeilenfehler im gespeicherten Text. Die unabhängigen Bildlesungen stimmen bei der Zeile überein, bei Abkürzungen bleiben Varianten. Der neue Befund betrifft die Fortsetzung des Fehlers in den Exporten und die zweite PID.
- Korrigiert. [[transcription-verification]] §8.1 und §9.8 trennen Prüfsignal, Textänderung und fachliches Urteil. Die Rangfolge der Fehlerarten war unbelegt. [[specification]], [[data]] und [[plan]] grenzen Status, Zähleinheit und Browserprüfung ein.
- Belege. Lokaler Stand `6105e12`, Ergebnis-JSON, Page-JSON und beide TEI-Dateien von 1475, `candidate-v4/overlaps.json` und `editor-check.json`. Keine Änderung an Lesungen, Registereinträgen oder älteren Journalabschnitten.

### 2026-12-12 M12, isolierte SZD-Arbeitsfassung

- Anlass. Bildposition, Seitenwechsel, beschriebene Einheit und editorische Freigabe müssen einzeln prüfbar sein. Einstieg in [[transcription-verification]] unter „Lokale SZD-Arbeitsfassung und Gegenprüfung“.
- Befund. In candidate-v4 sind 2.574 PID-Entwürfe mit 21.596 Bildpositionen und 21.593 Seitenwechseln erfasst. 2.428 Entwürfe enthalten Text auf mindestens einer Seite. 175 Header haben verschiedene Beschreibungen, bei 28 fehlt der Katalogtreffer. Die Bildprüfung ergänzt gegenüber v3 für 700 von 721 Positionen alternative Bilddateien. Acht Gruppen haben jeweils vollständige bytegleiche Bildfolgen. Für 179, 196 und 197 beruhen Teile der Übereinstimmung mit 198 auf dieser Ergänzung.
- Gegenprobe. Die drei Bilder von 1338 und 1475 stimmen schon vor der Ergänzung überein. Bei 1475 erscheint die Zahl 10 340 in der mit „Aug 39“ beginnenden Transkriptionszeile und der Text erneut auf der Farbaufnahme. Die Bildlesungen ordnen die Zahl der Zeile „Okt 37“ zu. Währung, Abkürzungen und Bedeutung der Notiz bleiben fachlich zu prüfen. Bei 3034 entsprechen die Bilder 5 und 6 dem getrennten Fragment 3528. Die spätere Bildliste zu B1.110 lässt diese Aufnahmen aus. Die alten Fassungen bleiben erhalten.
- Korrigiert. 2780 enthält den am Druck belegten Zeilenwechsel zwischen „Reich“ und „besaß“. 1338 und 3528 haben vorläufige Lesungen. Sieben abgetrennte Katalogverweise erhalten explizite Dateiziele. Bei 878, 883 und 1757 verweist der Aufbewahrungsort auf eine Personenkennung. Der Vorschlag SZDSTA.1 bleibt außerhalb der Quelltexte.
- Entschieden. Keine Zusammenlegung von PIDs, keine Übernahme in die gemeinsame Edition. Bei 1618 fehlen Bilder 3 und 4, bei 231 die Positionen 96 und 188 bis 192, bei 2340 Bild 3, bei 2430 die Bilder 2 bis 7, bei 2454 Bild 7, bei 2934 Bild 6, bei 524 Bild 2 und bei 672 alle drei Bilder. Für 231 widersprechen sich die Längen der Listen. Die TEIs 1877, 2539, 2960 und 672 enthalten nur Lücken im Text. 997 SZDAUT-Beschreibungen bleiben ohne bestätigte Objektzuordnung.
- Vergleich. Im SIDE-Katalog stehen 2.578 SZD-Basen. Sieben nur dort enthaltene Altkennungen haben keine Seitenwechsel. 672, 1338 und 3528 kommen in v4 hinzu. Von den 2.571 gemeinsamen PIDs erhalten 1877, 2539 und 2960 zusätzlich 312, 60 und 65 Positionen. Die drei neuen PIDs ergänzen acht. Drei Zweitaufnahmen in 1338, 2780 und 3528 erhalten keinen eigenen Seitenwechsel. Hersch historisch umfasst 285 Dateien, davon 237 mit mindestens einem nicht aufgelösten lokalen Faksimileziel. Im gesonderten Hersch-Checkpoint stimmen bei 286 Dateien alle 4.152 Seitenanker mit dem Ledger überein. 485 Lücken bleiben erhalten.
- Geprüft. RNG und eingebettete Regeln sowie lokale Strukturprüfungen liefen für den gesamten Kandidaten. Der Browserdurchlauf prüfte acht Entwürfe. Drei unabhängige Agenten prüften Teilfragen zu Bestandsgrenzen, Editor und Vergleich. Die fachliche Doppelprüfung des Gesamtbestands steht aus. Die Korrekturdistanz im bestehenden HTR-Vergleich beträgt 1.603 Operationen auf 251.061 Zeichen, ohne unabhängige Referenz.
- Belege. Lokaler Ordner `szd-tei-review-20261212`, Baseline `52c6afaa`, `candidate-v4/manifest.json` mit SHA-256 `ddfc2f03e25c9a86be76ddb5c745b303f8185dd4633cad37bfc2acfc091aff1c`, daneben `validation-v2.json`, `review.json`, `authority-check-v2.json`, `overlaps.json` und `editor-check.json`. Der versionsgetrennte Vergleich steht in `stage-comparison-v3.json` im übergeordneten Ordner.

### 2026-12-12 Bildprüfung der Referenz

- Anlass. Im lokalen SIDE-Pilot wurden dieselben Scans zweimal blind und einmal mit sichtbarer Vorfassung gelesen.
- Befund. Bei `o_szd.1270` auf Scan 2 widersprechen die Bildlesungen der bestätigten Fassung. Der Scan stützt „notamment à Toscanini“. Die bestätigte Fassung enthält „{en} Touraine“. Der Abstand zur Referenz kann also durch eine sachlich begründete Korrektur wachsen.
- Entschieden. Objektstatus und Prüfung einer konkreten Stelle bleiben getrennt. Bei P10 umfassen die Bildlesungen auch die Briefmarken. P12 hat zusätzliche Randtexte. Beide Fälle bleiben außerhalb des gepaarten Vergleichs.
- Korrigiert. Nur der zweite lokale Export enthält die drei punktuellen Änderungen auf P09. Die Quelldaten blieben erhalten.
- Geändert. Im lokalen Arbeitskorpus dokumentiert `readings-2.json` die Lesarten. Die Bilddateien der Hilfskennungen 99001 bis 99005 sind seitenweise bytegleich mit den Scans der Objekte 3020, 3132, 3144, 3155 und 3166 in dieser Reihenfolge.
- Belege. Exporter `68a7ed4`, `edition-corpus-2026-12-12/pilot/score.py`, `alias-hashes.json` und beide Exportmanifeste. Alle 2.583 Dateien der zweiten Fassung bestanden die Prüfung gegen TEI All.

### 2026-12-12 Basis-TEI und Zeichenfehlerrate

- Anlass. Aufbau eines lokalen Vergleichskorpus aus dem Scaninventar.
- Befund. Die bisherigen Exporte enthielten doppelte IDs und ein XML-Steuerzeichen. Die Levenshtein-Auswertung ließ bei vier leer korrigierten Seiten 110 Einfügungen aus.
- Entschieden. Im separaten Export bleiben Lücken und mehrdeutige Seitenbindungen sichtbar. Bei `o_szd.1888` bestätigt die Bildprüfung die Negation auf Scan 1. Auf Scan 3 stehen im Druck zwei Striche um das Wort Hand.
- Korrigiert. Der Vergleich mit den bestätigten Texten ergibt 1.603 Editieroperationen bei 251.061 Referenzzeichen. Die Auswertung ausschließlich bearbeiteter Seiten trennt die Korrekturquellen.
- Geändert. [[transcription-verification]], [[INDEX]], Basisexport, beide CER-Berichte und Regressionstests.
- Belege. Ausgangsstand `98216ae`, `pipeline/export_base_corpus.py`, `pipeline/report_cer_confirmed.py --json`, `reports/cer-from-edits.md`. Die 2.583 lokal erzeugten TEI bestanden die Prüfung gegen TEI All, 2.426 enthalten Text.

### 2026-12-12 Reichweite früherer Freigaben nach einem Neulauf

- Anlass. Abgleich der Fehlertypologie mit den gespeicherten Transkriptionen.
- Befund. In `dcfaa23` wuchs der Umfang bei `o_szd.1888` von fünf auf 14 Seiten und bei `o_szd.194` von fünf auf 135 Seiten. Beide Freigaben fehlen danach. Bei ersterem fehlen zwei Korrekturen, bei letzterem die Begründung zur durchscheinenden Schrift auf Seite 4.
- Entschieden. Der Vergleich unterscheidet den Seitenkonsens, die Lesart und den Umfang der Objektfreigabe.
- Korrigiert. Die Beispiele in §9.5 sind in §9.7 dem früheren Stand zugeordnet. Die Daten und Freigaben blieben unverändert.
- Geändert. [[transcription-verification]] §9.7.
- Belege. `0c5cd1c`, `dcfaa23^..dcfaa23`, `a9bccaa`, der Entwurf in `results/groundtruth/o_szd.1888_gt_draft.json` und die Vergleichsregel in `pipeline/generate_gt.py`.

### 2026-12-12 Suche nach Provenienzmerkmalen im Korrespondenzbestand

Ein Agent verglich in [[dia-xai-integration]] §7 die gespeicherten Ausgaben in `a9ac846` für 65 Objekte mit 139 Seiten. Für „Andree“ ergaben sich im Ausgangstext 2 Objekte, mit den Notizen 34. In der Arbeitsfassung waren es 9 und mit denselben Notizen 35. Die zusätzliche Suche nach „Ex Libris“ in Arbeitsfassung und Notizen ergab insgesamt 40 Objekte. Hinzu kamen `o:szd.912`, `o:szd.922`, `o:szd.927`, `o:szd.928` und `o:szd.1636`. Im Katalogstand `703638b` ist die Sammlung bei allen 65 Objekten verzeichnet. Der Ausdruck „Andree“ fehlt in allen gespeicherten `context`-Feldern. Die Auswertung erfolgte ohne neuen Modellaufruf oder Änderung eines Prüfstatus.

### 2026-12-12 Datierung und Modellkontext getrennt

Der Abgleich von `context` und der ersten Transkriptionsseite in `results/autographen/o_szd.3049_gemini-3.1-flash-lite-preview.json` zeigt, dass das Modell das vollständige Datum vorab erhielt. Die README verlinkt den Eingabekontext. [[editorial-methodology]] erläutert die Prüfung ergänzter Angaben. Der Viewer übernimmt beim Neuaufbau auch die bisherigen Änderungen der Wissensdokumente.

### 2026-12-11 Transkription und Datierung am Faksimile prüfen

Die README verlinkt die erste Seite von SZ-AAP/B1.111 und SZ-AAL/B1.124. Der öffentliche Viewer liefert beide Objektkennungen und die zugehörigen Bildadressen in den Sammlungsdateien aus. Die Prüfhinweise betreffen eine Einfügung und die Unterscheidung zwischen Datumszeile und Katalogtitel. Der Prüfstatus der Objekte bleibt unverändert.

### 2026-12-10 Vault-Projektwissen in die Wissensbasis übernommen

- Anlass: Entscheidung des Operators, das Vault-Projektdokument zu SZD-HTR auf ein operatives Projektwissensdokument mit Verweisen zu kürzen, nachdem sein nur dort geführter Inhalt in die Wissensbasis übernommen ist.
- Befund: Nur im Vault standen der Entwurf für Normalisierungsprofil und Aggregation der CER mit blind transkribierter Vergleichsmenge, die Trennung von `source_check_status` und Review-Status, der Exilbrief-Anwendungsfall des Expert-in-the-Loop-Workflows und die doppelten Seitennummern in `o_szd.351`. Beim Abgleich mit dem Code zeigte sich, dass `report_cer_confirmed.py` und `report_cer_from_edits.py` mit verschiedener Edit-Distanz und Normalisierung rechnen und [[INDEX]] einen anderen Nenner nennt als §1.4 des Verifikationskonzepts.
- Entschieden: Der CER-Entwurf und `source_check_status` stehen als Vorschläge ohne Umsetzung in der Wissensbasis, die Entscheidungen als offen in [[plan]]. Die Dokumente bleiben nach der Projektentscheidung in [[INDEX]] deutsch.
- Geändert: [[transcription-verification]] (Abschnitt Normalisierungsprofil und Aggregation der CER (Entwurf), Verweis in §1.5), [[specification]] (Review-Modell), [[dia-xai-integration]] §6, [[data]] §9, [[plan]] (Offene Entscheidungen und Abhängigkeiten).
- Belege: Vault-Dokument `Projects/szd/SZD-HTR.md` im Stand vom 2026-12-09, `pipeline/evaluate.py`, `pipeline/report_cer_confirmed.py`, `pipeline/report_cer_from_edits.py`, Seitennummern in `results/werke/o_szd.351_*.json`.

### 2026-11-29 Export für o_szd.2215 reproduzierbar gemacht

- Anlass: Den versionierten Export für o_szd.2215 erneut aus den gespeicherten Eingaben erzeugen.
- Befund: Der erneute Export übernahm die aktuellen HTR-Seitennotizen und verlor den Geltungsbereich der historischen Freigabe.
- Entschieden: Für dieses Objekt gelten die bereits veröffentlichten Seitennotizen als Vorgabe für den Page-JSON-Export. Die TEI dokumentiert den Geltungsbereich, wenn der gespeicherte Status `approved` und der Text der belegten Fassung entsprechen.
- Korrigiert: Der wiederholte Export übernimmt die öffentlichen Notizen und kennzeichnet die Prüfung des gedruckten Textes in beiden TEI-Fassungen.
- Geändert: `pipeline/export_metadata.py`, beide Exporter und das Verifikationskonzept.
- Belege: `tests/test_export_2215.py` prüft je zwei erneute Läufe für o_szd.2215 und o_szd.2214. Eine Gegenprobe ändert den Text bei gleichbleibendem Status und prüft, ob der Export den fehlenden Geltungsbereich kennzeichnet.

### 2026-11-29 Export für o_szd.2215 nachgezogen

- Anlass: Transkription und Export zeigten unterschiedliche Lesungen und Prüfstatus.
- Befund: In der Transkription steht „Uhu“ auf Scan 1. Der frühere Export stammt aus dem Stand mit `agent_verified`.
- Entschieden: Die drei Exportfassungen werden nachgezogen. Der Geltungsbereich der historischen Prüfung wird in der Dokumentation festgehalten.
- Korrigiert: Lesung und überlieferter Status stimmen mit der Quelle überein. Die angereicherte TEI bewahrt die Unsicherheitsmarkierungen.
- Geändert: Page-JSON, Basis-TEI, angereicherte TEI und Verifikationsdokumentation.
- Belege: [Verifikationskonzept](transcription-verification.md), Page-JSON 0.2 und TEI All 4.11.

### 2026-11-28 SZD-Lesungen in denselben Bildregionen verglichen

- Anlass: Den explorativen Vergleich mit archivierter HTR und neuen Bildlesungen reproduzierbar machen.
- Befund: Die Normalisierung nach dem Annotationsprotokoll verändert bei der Nachrechnung sowohl den Zeichennenner als auch die Zahl der Zeichenoperationen. Eine handschriftliche Kataloglesung blieb ungeklärt und ging als Ausschluss ein.
- Geändert: `pipeline/score_frozen_regions.py`, Regressionstests und [[transcription-verification]].
- Belege: Der lokale Wiederholungslauf prüfte die Hashes der Bildzuweisungen, verglich die zugeordneten Textintervalle und schrieb beim erneuten Aufruf denselben JSON-Bericht.

### 2026-11-28 Aussage zur Bildbindung präzisiert

- Die Bildbindung aus dem Freeze gleicht die gespeicherte Scan-ID mit dem lokalen Bild ab und hasht die Bilddatei beim Einfrieren. Ein historischer Bildhash für den Vergleich mit der Eingabe des ursprünglichen HTR-Laufs fehlt. Die [[transcription-verification#Eingefrorene menschlich bestätigte Vergleichsfassungen]] hält die Prüfgrenze fest.

### 2026-11-28 Menschlich bestätigte Vergleichsfassungen eingefroren

- Anlass: Auftrag zur Wiederverwendung geprüfter SZD-Texte im agentischen Qualitätslauf.
- Befund: Der eingefrorene Bestand hält 63 Objekte mit 329 gespeicherten Scans fest. 240 Seiten enthalten auswertbaren Text und 239 haben eine passende lokale Bildbindung. Die Quelle der Baseline ist je Seite gekennzeichnet.
- Geändert: `pipeline/freeze_confirmed_reference.py`, Regressionstests und [[transcription-verification#Eingefrorene menschlich bestätigte Vergleichsfassungen]].
- Belege: Zwei identische Exporte und die Regressionstests für geprüfte Stände, Scanbindung und veraltete Hashes.

### 2026-11-28 Physische Scans und HTR-Abdeckung inventarisiert

- Anlass: Auftrag zur Bestandsprüfung für die agentische Qualitätsarbeit und den TEI-Rückweg.
- Befund: Der Audit glich 2.583 Katalog- und Backup-Objekte ab. Für 21.168 physische Scans ist ein Seitennenner belegt, bei zehn Katalogobjekten bleibt er offen. 1.571 erwartete Scans haben keine HTR-Seitenausgabe, 1.675 weitere enthalten einen Platzhalter. Der Bericht hält fehlende oder unlesbare Eingaben einzeln fest.
- Geändert: `pipeline/audit_scan_inventory.py` und die zugehörigen Regressionstests. Die [[tei-working-edition#Korpusweite Prüfung der Scanabdeckung]] beschreibt Ablauf und Reichweite.
- Belege: Zwei Vollkorpusläufe erzeugten dasselbe Inventar. Der Python-Testlauf bestand.

### 2026-11-18 Impressumslink im Footer des Viewers

- Anlass: Entscheidung des Operators vom 2026-11-18, dass jede öffentliche Projektseite auf das gemeinsame Impressum https://dhcraft.org/imprint/ verweist.
- Befund: Der Footer in `docs/index.html` nannte Projekt, Stefan Zweig Digital, Literaturarchiv Salzburg und die Bildquelle, aber kein Impressum. Ein eigener Impressumstext lag nicht vor.
- Entschieden: Der Footer erhält eine Zeile mit dem ausgeschriebenen Link, sonst bleibt er unverändert.
- Geändert: `docs/index.html`, dazu `docs/data/knowledge.json` aus `build_knowledge()`.
- Belege: Testlauf `python -m pytest tests/ pipeline/`.

### 2026-11-15 Zeichenfehlerrate gegen bestätigte Texte nachrechenbar gemacht

- Anlass: Auftrag des Operators vom 2026-11-15. Der Artikel zu Promptotyping nennt für die von Menschen bestätigten Objekte eine Zeichenfehlerrate, die ein Agent berechnet hatte und für die kein Skript im Repository lag.
- Befund: `pipeline/report_cer_confirmed.py` zählt über alle Seiten der Objekte mit Status `approved` oder `gt_verified` die Levenshtein-Distanz zwischen Rohausgabe und bestätigtem Text nach `normalize_text`, unverändert freigegebene Seiten zählen als fehlerfrei. Auf dem Stand der Ergebnisdateien, der seit dem 2026-11-10 unverändert ist, ergibt der Lauf die Seitenzahl und die Gesamtrate des Artikels. Für die Korrespondenz ergibt er 2,3 % statt der im Artikel genannten 1,9 %, die Herkunft der 1,9 % ist nicht dokumentiert.
- Entschieden: Die Zahl des Skripts gilt, der Artikel wird angeglichen. `report_cer_from_edits.py` bleibt für die bearbeiteten Seiten je Korrekturquelle zuständig.
- Geändert: `pipeline/report_cer_confirmed.py`, `pipeline/test_report_cer_confirmed.py`.
- Belege: Ausgabe von `python pipeline/report_cer_confirmed.py`, Testlauf `python -m pytest tests/ pipeline/`.

### 2026-11-14 Auflösung von handoff.md

- Anlass: Entscheidung des Operators vom 2026-11-14, dass ein Promptotyping-Repository kein `knowledge/handoff.md` mehr führt.
- Befund: Die Handoff-Datei enthielt keinen offenen Punkt.
- Entschieden: Übernommen wurde nichts, `## Open` steht auf `Nothing open.`. Das Journal beginnt mit `## Open`, das hält, was die nächste Session zum Weiterarbeiten braucht.
- Geändert: `knowledge/handoff.md` entfernt, `CLAUDE.md` und `knowledge/INDEX.md` lesen stattdessen den Anfang des Journals. Die generierte `docs/data/knowledge.json` führt die Datei bis zum nächsten Lauf von `build_knowledge()` weiter.
- Belege: Entscheidung des Operators vom 2026-11-14.

### 2026-11-10 Agententranskription der unvollständigen Objekte: Pilot trägt nicht

- Anlass: Entscheidung der Projektleitung, die unvollständigen Objekte ohne API-Schlüssel mit Claude-Code-Subagenten zu transkribieren; die fünf Objekte mit Bildlücken im Backup bleiben unverändert.
- Befund: Am Dateistand sind 67 Objekte unvollständig (16 `failed`, 51 `partial`), ohne die fünf ausgeschlossenen 62 Objekte mit 1.342 fehlenden Seiten, alle mit lokalem Scan, davon 976 in Gruppe A. Der Blindpilot an fünf freigegebenen Seiten aus fünf Gruppen ergibt gegen die freigegebene Fassung eine zeichengewichtete Levenshtein-CER von 6,1 Prozent für die Agenten gegenüber 1,1 Prozent für die frühere Gemini-Ausgabe; die Agenten liegen auf jeder Seite darüber. Die Referenzen sind korrigierte Gemini-Ausgabe und tragen deren Lesungen und Konventionen, an `o_szd.1083` S. 1 und `o_szd.2846` S. 1 auch sichtbare Lesefehler („L'Solée vous“ statt „L'Idée nous“, „denn heil der tollentrie[?]“ statt „denn mit der Vollendung ihres Wer-“). Der Sonnet-Agent hat in `o_szd.121` Schreibmaschinen-„o“ als Ziffer 0 wiedergegeben, eine Normalisierung aus den bekannten Fehlerklassen. `evaluate.cer()` liefert bei langen Seiten über `SequenceMatcher` Werte über 1 (`o_szd.2213`: 1,96 bei WER 0,03) und ist für diesen Vergleich unbrauchbar; gemessen wurde zusätzlich mit echter Levenshtein-Distanz.
- Entschieden: Das Weiterkriterium des Auftrags (nicht schlechter als die bisherige Modellausgabe, keine bekannte Fehlerart) ist nicht erfüllt, deshalb kein Durchlauf. Auch die drei Pilotobjekte (`o_szd.121`, `o_szd.1546`, `o_szd.2302`) gehen nicht in `results/`, weil ihre Übernahme ein Dateiformat für einen zweiten Erzeuger und eine Änderung an `build_viewer_data.py` verlangt hätte, die erst nach einem tragenden Pilot gerechtfertigt ist.
- Geändert: [[transcription-verification]] §10, [[plan]] Phase 4b.
- Belege: Ausgangsstand `3992555` (Arbeitsbaum sauber, `results/` unverändert); Messung, Agentenausgaben, Auftragsdateien und Skripte außerhalb des Repositorys im Belegordner der Standerhebung vom 2026-11-10 (`szd-htr-agententranskription-belege`).

### 2026-11-10 Hinweis auf den Experimentcharakter in Viewer und README

- Anlass: Auftrag der Projektleitung vom 2026-11-10, dass jede öffentliche Demo der Angebotsseite der Forschungswerkzeuge auf der ersten Ansicht und im ersten Absatz des README sagt, dass sie ein Experiment ist, was sie ist, was sie nicht ist und wohin Rückmeldungen gehören.
- Befund: Der Viewer nannte den experimentellen Charakter nur in der Meta-Beschreibung und auf der Projektseite, der Katalog als erste Ansicht trug keinen Hinweis. Das README nannte das experimentelle Teilprojekt, aber weder die Grenze der Nutzung noch den Ort für Rückmeldungen.
- Entschieden: Der Hinweis steht als ruhiger Textabsatz über dem Katalog, ohne Kasten und ohne Dialog, im README als Absatz nach Titel und Unterzeile. Der Stand im README folgt [[project]]: überwiegend ungeprüfte Modelltranskription, ein kleiner Teil agentisch oder menschlich geprüft, im Viewer je Objekt sichtbar.
- Geändert: `docs/index.html`, `docs/app.css`, `README.md`.
- Belege: Browserprüfung lokal im öffentlichen Modus bei 1440 und 390 Pixel, der Hinweis steht in der ersten Ansicht, kein seitlicher Überlauf, Konsole leer.

### 2026-11-10 Viewer auf dem Telefon, tote Diff-Reiter und lokale Schriften

- Anlass: Prüfung der öffentlichen Demo vom 2026-11-10 für die Angebotsseite der Forschungswerkzeuge (1440 und 390 Pixel, Konsole, Netzwerk).
- Befund: Bei 390 Pixel scrollte das Dokument seitwärts, weil die Kopfnavigation in einer Zeile blieb. In den Katalogkarten war die Regel, die PID, Gruppe und Sprache ausblendet, ohne Deklarationsblock mit der folgenden Regel verschmolzen, die Spalten blieben sichtbar und die Statusmarke lief aus der Karte. Die Reiter „Modellkonsensus“ und „Korrekturen“ der Diff-Ansicht trugen `onclick`-Attribute, die die Content Security Policy (`script-src 'self'`) blockiert. `switchDiffTab()` war deshalb seit Einführung der Reiter (`bd532e8`) nicht erreichbar, der Vergleich Original gegen Korrektur aus `edit_history` im Viewer nie zu sehen. Die Schriften kamen von einem externen Schriftdienst.
- Entschieden: Die Schriften liegen unter `docs/lib/fonts/`, die CSP erlaubt für Stile und Schriften nur noch die eigene Herkunft. Unter 600 Pixel bekommt die Navigation eine eigene Zeile, der Rücksprung „Katalog“ entfällt dort außerhalb des Viewers, weil der Titel bereits zum Katalog führt.
- Korrigiert: Reiter im Skript angebunden, `resetDiffMode()` setzt auch die Kopfzeilen der Reiter zurück, Kartenraster und Ausblendregel repariert.
- Geändert: `docs/index.html`, `docs/app.css`, `docs/app.js`, `docs/lib/fonts/`, [[architecture]].
- Belege: Browserprüfung lokal im öffentlichen Modus bei 1440 und 390 Pixel über Katalog, Statistiken, Methodik, Projekt, Hilfe und Viewer mit `o_szd.2213`: Dokumentbreite gleich Fensterbreite, Konsole leer, fremde Anfragen nur an `gams.uni-graz.at`. Offen bleibt, dass der Diff-Knopf ohne Modellkonsensus gesperrt ist und Objekte mit Korrekturen, aber ohne Konsensus ihre Korrekturansicht nicht erreichen.

### 2026-11-10 Neulauf der unvollständigen Transkriptionen am Schlüssel gescheitert

- Anlass: Entscheidung der Projektleitung, das Projekt ohne vollständigen Neulauf fertig auszuarbeiten und die unvollständigen Objekte agentisch nachzuziehen.
- Befund: Ein Inhaltsscan aller Ergebnisdateien nach `result.raw` und Platzhalterseiten findet genau die 67 Objekte mit `transcription_status` `failed` (16) oder `partial` (51, davon 18 aus dem Salvage, 33 mit Chunk-Platzhaltern), keines mit Review-Status. Die übrigen Ergebnisdateien tragen noch Signalversion 1.6 ohne das Feld, enthalten aber keine Platzhalter. Bei fünf Objekten fehlen im Backup Scans gegenüber der GAMS-Bildliste, damit ist die Prüffrage zu `o_szd.267` beantwortet. Der Neulauf mit `--force` (Standardmodell, unveränderte Prompts) brach nach zwei Objekten ab: Die API weist den Schlüssel aus `.env` mit 401 zurück, `_call_api()` meldet das als Rate Limit, weil der Fehlertext `GenerateContent` die Teilzeichenkette `rate` enthält. Keine Ergebnisdatei wurde verändert.
- Entschieden: Kein weiterer Lauf ohne gültigen Schlüssel und ohne Freigabe des Aufrufumfangs. Die Code-Korrektur der Fehlerklassifikation steht als Aufgabe in [[plan]], weil der Auftrag keine Pipeline-Änderung umfasste.
- Geändert: [[plan]] Phase 4b (Stand des Neulaufs, Bildlücken, Fehlerklassifikation).
- Belege: `3110115` (Ausgangsstand, Ergebnisdateien unverändert), `pipeline/transcribe.py` `_call_api()`

### 2026-10-30 CER aus Korrekturen nach Quelle getrennt

- Anlass: Audit vom 2026-10-30 zur Herkunft der Korpus-CER von 0,962 Prozent und zur Zahl menschlich geprüfter Objekte.
- Befund: `pipeline/report_cer_from_edits.py` nahm jede Seite mit `transcription_llm` auf, unabhängig von der Korrekturquelle. Alle 56 Seiten hinter dem Wert stammten aus agentischen Korrekturen (`agent_verified`). [[governance]] §4 nannte 21 mensch-geprüfte Objekte, `docs/catalog.json` weist 52 aus, im Stand vom 2026-08-07 bereits 44.
- Entschieden: Die CER aus Korrekturen wird je Quelle aus `edit_history.source` berichtet (human, agent, mixed, unknown) und nie zusammengelegt. `PAPER.md` und `PAPER-FINDINGS.md` bleiben nach `CLAUDE.md` eingefroren, die Korrektur steht als Hinweis in `paper/README.md`.
- Korrigiert: Neulauf 2026-10-30 ergibt 0,948 Prozent für agentisch korrigierte Seiten (56 Seiten, 40 Objekte) und 11,875 Prozent für menschlich korrigierte Seiten (34 Seiten, 23 Objekte). Die Bezeichnung „menschliche Korrekturen“ für den Agentenwert ist in `reports/cer-baseline-report-2026-04-02.md` berichtigt, die Objektzahl in [[governance]] verweist auf den Katalog als Quelle.
- Geändert: `pipeline/report_cer_from_edits.py`, `tests/test_cer_from_edits.py`, `reports/cer-from-edits.md`, `reports/cer-baseline-report-2026-04-02.md`, [[governance]], `paper/README.md`.
- Belege: `python pipeline/report_cer_from_edits.py`, `tests/test_cer_from_edits.py`

### 2026-10-28 verdichtet Journal

- Vorgängerstand: `3d7f216`
- Bereich: alle Einträge vom 2026-03-30 bis 2026-10-28 einschließlich der Liste „Offene Fragen (Stand 2026-04-03)“.
- Ergebnis: Die Sitzungsprotokolle sind auf die Felder der Vorlage Journal 0.6 umgeschrieben und stehen neueste zuerst. Behalten sind Entscheidungen mit Grund, Operator-Entscheidungen, Korrekturen, verworfene Alternativen, alle noch auflösbaren Commit-Hashes und die außerhalb zitierten Stellen mit ihrer Sessionnummer als Anker (Sessions 2, 3, 6, 7, 20, 23, 25b und 26, die Einträge vom 2026-06-08, 2026-07-31, 2026-08-26, 2026-09-25, 2026-10-19 und 2026-10-28). Die Kopfnotiz zur Reihenfolge entfällt, weil die Einträge jetzt nach Datum stehen und doppelte Sessionnummern im Eintrag selbst stehen. Noch offene Punkte, die kein anderes Dokument führte, stehen jetzt in [[plan]] unter „Aus dem Journal übernommene Punkte“. Statistiktabellen, Datei- und Funktionslisten, Stände, Wiedereinstiegsanleitungen und maschinenlokale Pfade sind ausschließlich über Git bewahrt.
- Korrigiert: Die Regel, vergangene Journaleinträge nicht umzuschreiben (`CLAUDE.md`, [[governance]], [[INDEX]], Eintrag vom 2026-10-28 zur Vereinheitlichung), gilt jetzt mit der Ausnahme der Verdichtung nach der Vorlage. Der frühere Wortlaut steht unverändert in `3d7f216`.
- Belege: `3d7f216`

### 2026-10-28 Vereinheitlichung nach Promptotyping-Vorlagen

- Anlass: Freigabe der Projektleitung am 2026-10-28. Die Wissensbasis trug gewachsene Dateinamen, die ihre Funktion nicht signalisierten, und es fehlten Projektbeschreibung, Specification, Architecture und Handoff.
- Entschieden: Die Dokumente folgen dem Naming Contract der Konvention. Jedes umbenannte oder aufgegangene Dokument führt seinen früheren Namen unter `aliases:`, sodass `build_knowledge()` alte Wikilinks und `docs/app.js` alte Lesezeichen umleiten. `review-findings.md` und die beiden Integrationsdokumente behalten ihren Zuschnitt. Vor dem Löschen eines aufgegangenen Dokuments wurde eine Deckungsliste gegen die Zieldokumente geprüft.
- Geändert: Die Zuordnung alt zu neu steht in [[INDEX]] unter „Frühere Dateinamen“ und in `paper/README.md`. Zitierter Stand vor der Vereinheitlichung ist `6f06c8e`, auf ihn beziehen sich Aussagen über die frühere Wissensbasis, auch im Paper zur Methode.
- Belege: `6f06c8e`, `5012d84`, `0a38677`, `91373bd`, `9cc5b97`, `6ff5c88`, `tests/test_knowledge_aliases.py`

### 2026-10-28 Kuratierung für die Fallstudie im Promptotyping-Paper

- Anlass: Das Repository dient als Fallstudie im Paper zur Methode. Eine lesende Prüfung hatte Widersprüche zwischen Wissensstand, Code und Rahmendokumenten gemeldet, jeder Befund wurde vor der Änderung gegen die Dateien geprüft. Ausgangsstand ist `9c5b836`.
- Befund: `CLAUDE.md` nannte CC BY 4.0 für alles, README, `LICENSE`, `CITATION.cff` und `codemeta.json` seit `2641b28` MIT für Code und CC BY 4.0 für Texte. Die Verifikationsdokumentation führte Modellkonsensus im Forschungsteil noch als validierten GT-Ersatz, während ihre Abschnitte zu Agreement Konsistenz ohne Korrektheitsaussage feststellen und das Dashboard ihn seit Session 23 nicht mehr zeigt. Die Empfehlung aus dem A/B/C-Experiment (Session 25b) wurde nie umgesetzt und nie verworfen. README und `CLAUDE.md` nannten allein Opus 4.6 als Modell.
- Entschieden: Inhaltliches wird vollständig korrigiert, Form nur dort, wo sie Lesenden von außen den Zugang erschwert. Reviews, Evaluationen und datierte Befunde bleiben als Beleg stehen. Die Modellangaben folgen den Co-Authored-By-Trailern. Personennamen Dritter in Wissensdokumenten und Berichten werden durch Rolle und Institution ersetzt, Git-Metadaten, Forschungsdaten und die Autorenzeilen unter `paper/drafts/` bleiben unberührt.
- Geändert: `CLAUDE.md` folgt in der Lizenz dem README. [[transcription-verification]] führt den aktuellen Stand zum Modellkonsensus mit der früheren Fassung datiert daneben. Die A/B/C-Empfehlung steht als offene Entscheidung in [[plan]]. Vorgabepfade in `config.py` und den Importskripten sind relativ zum Home-Verzeichnis gebildet. Das README hat den Abschnitt „How this was built“.
- Belege: `9c5b836`, `0cb9625`, `44cb5b0`, `52b6377`, `ca1ebf6`, `d03a285`

### 2026-10-19 Review-Session: Fehlerklassen am Faksimile, Viewer-Fix für Totalausfälle

- Anlass: Gegenlesen der Projekt-Reviewer:in (Universität Salzburg) am Faksimile, Befunde 3–6 in `reports/issue-review-fehlersammlung.md`.
- Befund: Bei Detailaufnahmen ergänzt das LLM am Bildrand angeschnittene Wörter aus anderen Scans und normalisiert sie (`o:szd.1056`). Fraktur-Drucke werden bei Konfidenz `high` über weite Strecken plausibel paraphrasiert („Genien“ → „Gatten“, „Weltfreunde“ → „weltfremden“, `o:szd.2745`, schwächer `o:szd.2759`, Handschrift `o:szd.263`), `needs_review` bleibt `false`. Gruppe F beschreibt den Basistext als Antiqua, beide Drucke sind Fraktur. Randnotizen, Bleistiftzusätze und Stempel fehlen im Text, weil das Annotationsprotokoll `[Marginalie:]` und `[Stempel:]` transkribiert, während die Gruppen-Prompts C, H und I beides in die Notizen schicken. Für Umstellungen fehlt eine Notation. Drei der vier Fehlerklassen sind für die Qualitätssignale unsichtbar, weil ergänzter, paraphrasierter oder weggelassener Text weder Länge noch Marker noch Sprache ändert. Das stützt die Regel, dass Approve „gegengelesen“ heißt.
- Geändert: `build_viewer_data.py` legt für Objekte ohne Seiten je Scan einen Platzhalter „Nicht transkribiert“ an, sodass der Viewer die Faksimiles der Totalausfälle zeigt. Die offenen Aufgaben stehen in [[plan]] Phase 4, die editorischen Entscheidungen in [[transcription-guidelines]] §8 Nr. 6–7.
- Belege: `624c6e0`, `a69b716`, `9c5b836`

### 2026-09-25 Totalausfälle: Salvage und Scans hinter Chunk-Platzhaltern

- Anlass: kostenlose Empfehlungen aus `reports/pipeline-totalausfaelle.md`.
- Befund: Parser-Stufe 6 (`_salvage_pages()`) übernimmt die vollständigen Seitenobjekte vom Anfang eines abgebrochenen `pages`-Arrays. Angewendet auf die gespeicherten Rohantworten rettete sie 18 Objekte teilweise, 300 Seiten, 187 mit Text, genau die Zahl des Reports. Die übrigen 16 Objekte bleiben Totalausfall.
- Korrigiert: „Die Liste war nicht geschlossen.“ Der Eintrag vom 2026-08-26 hielt die Liste der Totalausfälle für geschlossen. Die Platzhalter, die der Chunk-Modus für fehlgeschlagene Chunks einsetzt, klassifizierte `_classify_page()` jedoch als `blank`, sodass 33 weitere Objekte mit 1.373 Scans, fast alle Werke, als Objekte mit vielen Leerseiten statt als unvollständig im Katalog standen. Gültig ist `quality_signals` v1.7 mit dem Feld `transcription_status` (`complete`, `partial`, `failed`), beschrieben in [[transcription-verification]].
- Entschieden: Ein geretteter Teil trägt `result.salvage` und `confidence: low` und löst im Live-Lauf trotzdem den Retry aus. Nur die betroffenen Objekte wurden neu berechnet, weil ein vollständiger Backfill die Signale approbierter Objekte verändert hätte, deren Text nach Korrekturen nicht mehr zu den Signalen passt. Verworfen: ein engeres `max_output_tokens`, weil die Schleifen ohnehin am Ausgabelimit enden und echte Zeitungsseiten nahe daran liegen. Exporte nur auf einem Rechner mit Backup, weil ohne Backup still Felder aus `metadata.json` wegfallen.
- Geändert: [[plan]] Phase 4b (Neulauf, Neuexport, veraltete Signale nach Korrekturen).
- Belege: `b1171f8`, `tests/test_salvage.py`

### 2026-08-26 Review-Session: 34 Totalausfälle erhoben, Viewer nachgezogen

- Anlass: Redigier-Runde der Projekt-Reviewer:in (Universität Salzburg) am lokalen Dev-Server.
- Befund: Objekte ohne `pages`-Array lassen sich nicht redigieren. Ein Scan aller Ergebnis-JSONs fand 34 solche Fälle, verteilt über vier Sammlungen, keines mit Review-Status, „die Liste ist geschlossen“ (korrigiert am 2026-09-25). In 28 der 29 Wiederholungsschleifen wiederholt das LLM Leerraum oder ein Markup-Zeichen der eigenen Transkriptionskonvention, also dort, wo das Annotationsschema legitime Wiederholung vorsieht. Der Ausfall ist damit an Materialeigenschaften gebunden. `parse_api_response()` hatte keine Stufe, die abgeschlossene Seitenobjekte aus einem abgeschnittenen Prefix übernimmt.
- Entschieden: Objekt- und Seitennavigation werden optisch getrennt, weil sie sich bisher nur durch das Pfeilzeichen unterschieden. Die Editionsrichtlinien kommen als Panel „§ Richtlinien“ an den Ort der Arbeit, mit einer Markup-Leiste im Edit-Modus. Die Leiste schreibt nicht selbst durch, damit nicht jeder Klick ins Pipeline-JSON geht.
- Geändert: `reports/pipeline-totalausfaelle.md` mit Liste und Empfehlung. Die Pflege der Editionsrichtlinien steht in [[plan]] Phase 4a.
- Belege: `a693993`, `c49be4e`, `cc45c93`

### 2026-08-21 Proto-Edition-Manuskript als Forschungsartefakt eingeordnet

- Entschieden: Das im Juli 2026 abgeschlossene Manuskript wird nicht eingereicht. `paper/` bleibt als datierter Forschungsstand mit Evidenzbasis erhalten und bildet keine Publikationspipeline mehr ab.
- Geändert: Die dauerhaften Erkenntnisse liegen in [[editorial-methodology]] (editioneller Status pro Objekt, Betriebskontexte, Provenienzmodell, agentische Arbeit), in `reports/cer-baseline-report-2026-04-02.md` (korrekturbasierte CER mit ihren Grenzen) und in [[architecture]] (Trennung von Ergebnisartefakten, deterministischen Exporten und veränderlichen LLM-APIs). Zwei historische Journalverweise, die als tote Wikilinks gerendert wurden, sind repariert.
- Belege: `3e2c89b`

### 2026-07-31 Wissensbasis nachträglich an der Konvention ausgerichtet

- Anlass: das Methodenpaper „Promptotyping. Translating Research Data into Research Artefacts through Context Engineering and Agentic Engineering“, das dieses Repository als Fall führt.
- Entschieden: Die Ausrichtung geschah ausdrücklich post hoc. Die Evidenzzitate des Papers zeigen auf den Stand davor, `eb632d1`, und bleiben dort gültig. Die Runde setzte Metadaten nach und änderte keinen Inhalt und keinen Dateinamen. `created` und `updated` blieben unangetastet, weil die Korrektur `e67dc22` die handgesetzten Entstehungsdaten bewusst gegen die Git-Daten stehen ließ. `generated-with` steht nur, wo die Git-Historie ein einziges Modell über die ganze Dateigeschichte ausweist, weil ein berührender Commit keine Erzeugung belegt. Dokumente ohne passende Vorlage bleiben freihändig mit Begründung im Index, weil eine begründete Lücke eine Entscheidung ist.
- Geändert: Frontmatter und Vorlagenzuordnung aller Wissensdokumente. Der Index erhielt eine Zuordnungstabelle ohne Wikilinks, damit `parse_index_sections()` keine Pseudo-Sektion erzeugt.
- Belege: `eb632d1`, `11a9fc4`, `e67dc22`

### 2026-07-30 Hygiene-Runde: Root konsolidiert, Index modernisiert, Trust-Modell belegt

- Befund: Die Antragsbeschreibung des Vertrauensmodells hält am Code. Die vier Stufen sind gespeicherte Zustände und aus keinem Score abgeleitet, der Maschinenzustand überlebt die Korrektur in `transcription_llm` und `edit_history`, und Prüfstufe, Konfidenz und Signale werden nirgends verrechnet. Drei Abweichungen bleiben dokumentiert. `gt_verified` ist implementiert, aber kein Objekt trägt die Stufe. `import_reviews.py` kann einen fünften Wert `reviewed` schreiben, den weder die Beschreibung noch `isHumanChecked()` kennt. Die Anzeige fasst Stufe 0 und 1 bewusst zusammen (Operator-Entscheidung vom 2026-06-10). Die Annahme „kein Test vorhanden“ stimmte nicht, `pipeline/test_*.py` enthielt bereits Regressionstests.
- Entschieden: Berichte und Manuskript ziehen nach `paper/` statt nach `docs/paper/`, weil `docs/` das GitHub-Pages-Root ist. `knowledge/dia-xai-integration.md` wird nach der Auflösung von EQUALIS am 2026-07-18 als Verhältnisbestimmung neu geschrieben, der historische Stand bleibt als eigener Abschnitt. Neue Tests prüfen Page-JSON gegen das Schema und die Übergänge der Vertrauensstufen, weil Page-JSON der Vertrag mit teiCrafter, PAGE XML und METS ist. Die Arbeit wurde auf parallele Commits in `origin/main` rebased.
- Geändert: README-Abschnitt „Trust tiers and verification provenance“, [[dia-xai-integration]], `tests/`, `.github/ISSUE_TEMPLATE/`. Die offenen Punkte zu `gt_verified` und `reviewed` stehen in [[plan]].
- Belege: `eb632d1`

### 2026-07-27 Katalog-Triage nach einzelnem Qualitätssignal

- Anlass: Operator-Feedback, `needs_review` soll gefiltert mit Grund sichtbar sein.
- Befund: Die Precision der Signale unterscheidet sich stark (Seitenlänge und Bild-Text 100 %, Sprache 50 %), sodass eine gemeinsame Liste eine verlässliche mit einer zur Hälfte falsch-positiven Arbeitsliste mischt.
- Entschieden: Ein Filter je Signal mit klickbaren Gründen in der Status-Spalte. Der Signalfilter setzt bewusst keinen impliziten Ungeprüft-Filter, damit ein Signal auch über geprüftem Bestand nachschlagbar bleibt.
- Belege: `ac0e3db`, `cb22505`

### 2026-06-21 AAL-Lebensdokumente L1–L13 und Branch-Sicherung nach main

- Befund: Die Book-XMLs der Lieferung tragen keine `<idno>`. Cirilo vergibt PIDs alphabetisch, daher L10 vor L2.
- Entschieden: Die PIDs werden über den `mods:title` aufgelöst. Die TEI wird aus der Katalog-TEI `SZDLEB.xml` übernommen statt generiert, damit GND, Provenienz und Maße erhalten bleiben, und die Sprache kommt aus dem Katalog statt aus dem Cirilo-METS. Auf die Frage des Operators, ob der Branch `chore/frontmatter-migration` getrennt bleibt, entschied die Agent-Session in der Editionsphilologie-Persona, ihn abzuschließen und per Fast-Forward nach main zu bringen. Gründe waren, dass das Betriebsmodell der Leitstelle keine getrennten Feature-Branches vorhält, die Arbeit reversibel war und nichts genuin Neues öffentlich wurde. Die Entscheidung ist revidierbar.
- Belege: `f66a4e8`, `4b5d7f1`, `reports/aal-ingest-restliste.md`

### 2026-06-11 AAL B3-Nachzug: Re-Export, Ingest, Onboarding, Request-Timeout

- Befund: Der Re-Export ist doppelt verschachtelt, sodass Folder-Matching tiefenrobust sein muss. B3.108 blieb ohne Viewer-XML. Ein mitgelieferter Katalog `SZ-AAL_B3.xlsx` beantwortet die frühere Sprachfrage für B3. Die Signatur steht im `mods:title` und nicht in `note[@type=signature]`. Der genai-Client hatte kein Request-Timeout, sodass ein einzelner rate-limitierter Bild-Call den ganzen Batch einfror.
- Entschieden: Client-Timeout und retrybare `timeout`/`deadline`-Fehler in `_call_api`. Die Sprache wird weiterhin nicht aus dem METS übernommen, die Anreicherung aus dem Katalog bleibt ein eigener Strang. Die Korrekturmeldung an die Erschließung ging mit der Kontrollliste hinaus.
- Belege: `7bebfcd`, `reports/aal-ingest-restliste.md`

### 2026-06-10 Session 26 (Nachtrag 3): Agent-Triage und Signal v1.6 für Umschlagseiten

- Befund: Drei Agenten triagierten die geflaggten AAL-Objekte Bild gegen Text, Ergebnis in `reports/aal-review-triage.md`. Zwei Objekte scheiterten an einem Repetition-Runaway, der das JSON sprengt (`o_szd.3135`, `o_szd.3375`), vier blieben strittig für die Operator-Sichtung. Sieben Flags gingen allein auf kurze Umschlag- und Adressseiten zurück, die gegen den Median langer Briefseiten gemessen wurden.
- Entschieden: `quality_signals` v1.6 nimmt Umschlagseiten über `_is_envelope()` von der Längenanomalie aus. Die Runaway-Objekte laufen seitenweise neu, weil Einzelseiten-Verarbeitung die Schleife zuverlässig bricht. Die Fehler in `o_szd.3375` korrigierte ein Agent mit `edit_history` und Roh-Output in `transcription_llm`. Operator-Regel ab diesem Tag: Subagenten laufen mit Modell-Override auf Opus oder Sonnet.
- Korrigiert: Die Bezeichnung v1.6 trug im Eintrag zu Session 21 (2026-04-03) schon die Precision-Evaluation. Im Code (`pipeline/quality_signals.py`) bezeichnet v1.6 die Umschlag-Ausnahme.
- Belege: `8c35e4f`, `a96cd7f`, `09074ba`, `tests/test_quality_signals.py`

### 2026-06-10 Session 26: Statusmodell mit drei Stufen und zwei Datenströme je Seite

- Anlass: Operator-Feedbackrunde.
- Befund: `import_reviews.py` hatte bis dahin keine Sicherung des Roh-Outputs.
- Entschieden: Operator-Entscheidung, das Statusmodell der Anzeige auf drei Stufen zu vereinfachen. Mensch-geprüft gilt als verifiziert und Ground-Truth-fähig und ersetzt Geprüft und Verifiziert, Agent-geprüft ersetzt Auto-geprüft, „Review nötig“ ist nur noch Triage-Hinweis innerhalb von Ungeprüft. Die gespeicherten Werte bleiben unverändert. Operator: „Tabelle nicht klickbar machen“, das klickbare Signatur-Präfix entfällt. Operator-Regel: Code-Kommentare englisch und kompakt. Operator-Entscheidung zum Datenstrom-Modell: Jede Seite führt `transcription` als Arbeitsfassung und `transcription_llm` als unveränderlichen Roh-Output, gesetzt beim ersten Edit in `serve.py` und `import_reviews.py`. Damit ist jede menschliche Korrektur eine CER-Messung gegen den Roh-Output.
- Geändert: [[governance]], [[specification]], `report_cer_from_edits.py`.
- Belege: `78fa30f`, `6098153`, `6d8a13d`, `cf8390a`

### 2026-06-10 Session 26: AAL-Batch abgeschlossen, Katalog-Filter als Registry

- Befund: Der AAL-Voll-Batch endete mit zwei Restanten ohne Faksimiles, „Stichproben o_szd.3307/3100 bestaetigen Diskriminanz der Selbsteinschaetzung“. Diese Lesart steht gegen die Befunde der Sessions 6, 22 und 23 und des Reviews vom 2026-10-19, nach denen die Selbsteinschätzung nicht unterscheidet.
- Entschieden: Die Katalog-Filter werden als deklaratives Registry (`FILTER_DEFS`) geführt, ein neuer Filter ist ein Registry-Eintrag (Operator-Auftrag). Bestandseinheiten leitet die Pipeline aus der Signatur ab (`derive_unit()`). Die Einheitsbegriffe sind Arbeitsbegriffe, deren offizielle Bezeichnung über die Korrekturmeldung an die Erschließung geklärt wird. Die Sammlungs-Integration wurde nach Operator-Freigabe gepusht.
- Belege: `f9f111b`, `05917a3`, `842d117`

### 2026-06-10 Autographen (SZ-AAL): GAMS-Verifikation und fünfte Sammlung

- Befund: METS kommt von `archive/get/{pid}/METS_SOURCE`, `{pid}/METS` liefert 404. Die Zuordnung Scan zu `IMG.n` ließ sich über die Bildmaße im METS gegen die lokalen JPEG-Header prüfen, ohne Download. Cirilo setzt pauschal die Sprache „Deutsch“ in die MODS, was im Pilot 9 von 10 falsche `language_mismatch`-Flags erzeugte.
- Entschieden: Die Sprache wird nicht in `metadata.json` und TEI übernommen, das LLM erkennt sie selbst, `mets.xml` bleibt als Beleg. Die Sammlung `autographen` steht in `COLLECTIONS` am Ende, weil die Reihenfolge den Tie-Break bestimmt.
- Geändert: [[data]] Abschnitt zu den Autographen, `reports/aal-ingest-qa.md`.
- Belege: `f9f111b`, `reports/aal-ingest-qa.md`

### 2026-06-09 Session 25b: A/B/C-Transkriptions-Experiment (Vision-Auswertung)

- Anlass: Welcher Hebel verbessert die Transkription schwerer Kurrentschrift am meisten? Getestet wurden gegen die Kontrolle (`gemini-3.1-flash-lite-preview`) V1 mit Unsicherheits-Kalibrierung und Feld `uncertain_words`, V2 mit reichem Metadaten-Kontext und V3 mit dem stärkeren `gemini-3-flash-preview`, auf sechs AAL-Objekten mit 20 Seiten. Als belegt galten nur am Faksimile eindeutig entscheidbare Stellen.
- Befund: V3 liest den Poststempel „BATH / SOMERSET“ richtig, wo Kontrolle und V1 „HAMPSTEAD“ lesen, und korrigiert stille Fehler der Kontrolle („Garage“ statt „Sarge“, „Glaskasten“ statt „Glashütten“). V1s `uncertain_words` zeigen verlässlich auf die Fehlerstellen, ohne sie zu reparieren. V2 halluziniert „Hier in Bath musiciert“, weil der Metadaten-Prior „Entstehungsort: Bath“ in den Text sickert, und unterdrückt Unsicherheitsmarker. Zeichenmenge ist kein Qualitätsmaß.
- Entschieden: Empfehlung für den Produktivlauf `gemini-3-flash` als Basismodell mit `uncertain_words`, reines Typoskript könnte bei Flash Lite bleiben. Verworfen: V2, „netto negativ/gefaehrlich“ wegen belegter Prior-Leckage. Feine Paläografie auf Wortebene bleibt der Fachperson.
- Korrigiert: Die Empfehlung wurde nie umgesetzt und nie verworfen (Eintrag vom 2026-10-28). Sie steht als offene Entscheidung in [[plan]].
- Belege: `849ba88`

### 2026-06-09 Session 25: AAL-Lieferung, GAMS-Ingest-Vorbereitung, lokale Faksimiles

- Befund: Der Batch B3 der Lieferung war quellseitig unvollständig, ein Re-Download ergab eine identische Kopie. Lightroom-Kataloge waren in einzelne Objektordner mitexportiert. Bei schwerer violetter Kurrent produziert das LLM flüssiges Deutsch und markiert kaum Unsicherheit, wie schon in den Sessions 19 und 20.
- Entschieden: Noch nicht ingestierte Objekte erscheinen als Platzhalter mit Ingest-Label, ihre Faksimiles liefert `serve.py` lokal und gegen Traversal geschützt aus. Ein kontrolliertes A/B/C-Experiment soll den besten Hebel bestimmen (Session 25b).
- Korrigiert: Der Eintrag trug Entscheidungen und Statistik der Layout-Arbeit vom 2026-04-03. Sie stehen jetzt beim Eintrag „Session 24: Layout-Pipeline Refactoring“.
- Belege: `8453ac6`, `766b30e`

### 2026-06-08 Dedup: korrespondenzen-Discovery TEI-kanonisch

- Befund: Das Backup listet 34 Lebensdokumente-Objekte physisch doppelt, in `korrespondenzen/` und `lebensdokumente/`. `discover_objects()` scannte blind und transkribierte sie unter beiden Sammlungen, teils mit dem falschen Prompt. Die korrespondenzen-TEI katalogisiert auf Konvolut-Ebene ohne Einzelbrief-PID, das ist kein Parser-Bug. Die Zahl 34 ist von den 34 leeren `pages[]` der Coverage-Diagnose abzugrenzen, gleiche Zahl, anderes Phänomen.
- Entschieden: Die Discovery filtert TEI-kanonisch. Eine PID in einer TEI bestimmt die Sammlung, ein Orphan fällt an die erste Sammlung in `COLLECTIONS` mit Backup-Verzeichnis. Die verwaisten korrespondenzen-Ergebnisse wurden entfernt. Ein adversarischer Multi-Agent-Review fand keine funktionalen Bugs.
- Geändert: [[data]] Abschnitt TEI-Metadaten vs. Backup.
- Belege: `fb48ca0`, `50a9467`, `cb9cdd6`

### 2026-06-08 TEI v2: Marker-Anreicherung erweitert und Coverage-Diagnose

- Befund: `diagnose_coverage.py` fand 34 stille Transkriptions-Fehlschläge mit Bildern und leerem OCR sowie reine Leer-Objekte und schrieb `reports/coverage-gaps.json`. Den Neulauf löst das Skript nicht aus, er ist eine Operator-Entscheidung.
- Entschieden: Marker v2 bleibt line-lokal und fail-safe auf Literal. Stempel werden zu `<note>`, `[...]` mitten in der Zeile zu `<gap>`, mehrzeilige Spans bleiben bewusst literal. Notizen werden nur hinter `--carry-notes` mitgenommen und als maschinell und ungeprüft attribuiert, der Default bleibt byte-identisch.
- Korrigiert: Nachtrag Marker v2.1 nach adversarischer Semantik-Prüfung durch drei Review-Agenten. Blocker war `{x}` → `<add>`, weil das LLM `{}` massenhaft als Wortsegmentierungs-Rauschen setzt und nur ein kleiner Teil echte Einfügungen sind. Ein konservativer Filter senkte `<add>` von 15.872 auf 3.013 und entfernte damit rund 12.900 falsche Editionsaussagen. Dazu entfielen Attribute, die das Protokoll nicht kodiert (`reason="illegible"` an `<unclear>`, `@rend` an `<del>`, `@place` an `<add>`), und Stempel wurden nach Protokoll differenziert. Wohlgeformtes TEI besagt nichts über die Richtigkeit seiner editorischen Aussagen.
- Belege: `0fceaa4`, `pipeline/test_marker_enrich.py`

### 2026-06-08 TEI-Export: Page-JSON → teiCrafter (deterministisch)

- Befund: Die leeren TEI-Dateien gehen auf leeres `pages[]` stromaufwärts und auf reine Faksimile-Objekte zurück, kein Konverterfehler.
- Entschieden: `pipeline/export_tei.py` ist ein Python-Port des teiCrafter-Referenzprototyps mit bit-identischer Ausgabe, ohne LLM. Die Marker-Anreicherung konvertiert in v1 nur das line-lokal Eindeutige, weil ein früherer Entwurf für die ganze Seite und alle Marker bei der adversarischen Prüfung unsicher war. Seiten-Notizen fallen per Default weg, weil sie CER-neutral sind, ihr nützlicher Teil schon in `page.type` steht und der Rest unzuverlässig ist.
- Geändert: [[teicrafter-integration]].
- Belege: `cb5633f`

### 2026-04-15 Session 26: Interface Documents-First und Paper-Claim-Traceability

- Anlass: Der am 2026-04-15 eingereichte Code4Lib-Abstract (Projektleitung mit einer Co-Autor:in vom Literaturarchiv Salzburg und der Projekt-Reviewer:in der Universität Salzburg) behauptet drei Funktionen desselben Codes je nach Deployment, eine konzentrische Vertiefung der Edition durch Review (Vogeler 2025) und Vault plus Journal als Audit-Trail. Alle drei waren im Code realisiert, aber nicht sichtbar.
- Entschieden: Documents-First ist Leitprinzip, jede UI-Entscheidung prüft, ob sie die Dokumente aus dem Sichtfeld drängt. Das Workspace-Panel ist per Default eingeklappt, das Transparency-Panel zieht vom Katalog auf die Projektseite, das Journal erscheint als Link statt als Teaser. Export-Trigger gibt es nur als kopierbare Kommandos. Die GitHub-API ist die einzige externe Laufzeitabhängigkeit. Auf Wunsch der Projektleitung entfiel der Untertitel mit dem Verweis auf Vogeler 2025, weil Theorie ins Paper gehört.
- Korrigiert: Chip und Progress Bar zählten verschieden, weil die Aggregation ein Objekt in mehreren Stufen zählte (`84a111c`).
- Belege: `47a0a01`, `1c89a85`, `0c351d9`, `7d63735`, `84a111c`, `ae8e98e`, `dd72e76`, `80f2b9a`, `e4e9ce5`

### 2026-04-12 Session 25: METS-Export, JSON-Härtung, „An“-Halluzination

- Befund: Werke-Objekte mit vielen Leerseiten lassen Gemini aus dem JSON-Format rutschen.
- Entschieden: JSON-Reparatur, Extraktion des JSON-Objekts aus umgebendem Text und automatische Aufteilung fehlgeschlagener Chunks in kleinere Blöcke. Der Korrespondenz-Prompt verbietet ein ergänztes „An“ vor dem Empfänger. `export_mets.py` erzeugt METS mit MODS aus der TEI.
- Belege: `ef699fd`, `157397c`

### 2026-04-03 Session 24: teiCrafter Pipeline-Modus und Page-JSON-Batch-Export

- Entschieden: Die TEI-Erzeugung geschieht in teiCrafter. Der teiHeader entsteht deterministisch aus den Metadaten, die body-Grundstruktur aus den Regionstypen, Briefe bleiben ein einziges `div`, weil Umschlagadressen und Briefköpfe keine Kapitelgrenzen sind. Page-JSON dient als Fallback, solange `export_mets.py` fehlt. Nicht gemacht: RelaxNG-Validierung gegen das offizielle TEI-Schema, übernommen in [[plan]].
- Korrigiert: Der Eintrag nannte `631931a` für den Page-JSON-Batch-Export. Der Hash ist in der Historie nicht auflösbar, der Export liegt in `45db71d`.
- Belege: `d99a31c`, `45db71d`, teiCrafter `77fd4be`

### 2026-04-03 Session 24: Layout-Pipeline Refactoring und stratifizierter Test

- Entschieden: Merge und Verify der Layout-Analyse laufen in einem VLM-Call, weil der längere Prompt die Qualität nicht verschlechterte. Deterministische Post-Processing-Filter fangen systematische VLM-Schwächen günstig ab, Prompt-Regeln wirken davor. VLM-Nichtdeterminismus ist akzeptiert, Sachfotos statt Dokumenten blieben offen.
- Geändert: [[layout-analysis-architecture]].
- Belege: `ef699fd`

### 2026-04-03 Session 23: Stats-Dashboard als epistemische Infrastruktur, Page-JSON v0.2, METS als Zielformat

- Befund: Die VLM nummeriert nach Manuskriptblättern und überspringt Rückseiten, sodass der Viewer ab Seite 2 das falsche Bild zeigte.
- Entschieden: Das Dashboard verliert Sektionen, die nicht gegroundet sind. Der Donut der VLM-Konfidenz entfällt, weil High, Medium und Low nicht diskriminieren, das DWR-Histogramm wegen rho=0.05 und der Modellkonsensus, weil Agreement keine Korrektheit belegt. Jede Visualisierung nennt das erzeugende Skript. Page-JSON ist internes Arbeitsformat, METS/MODS mit PAGE XML das Archiv- und Austauschformat, weil GAMS mit METS arbeitet und kein eigenes Schema zu pflegen ist. Die Seiten-Bild-Synchronisation (`_fill_missing_pages()`) ist ein Pipeline-Schritt.
- Geändert: [[architecture]] Abschnitt Archivformat, [[page-json-architecture]], [[specification]] Abschnitt Statistik-Dashboard.
- Belege: `5455b23`, `b24a878`, `3ebe908`, `f3d498e`, `09ee835`

### 2026-04-03 Session 22: Badge-System und Header

- Entschieden: „Ungeprüft“ ersetzt „LLM OK“, weil das Label sagt, was der Zustand ist. Die VLM-Konfidenz verschwindet aus der Qualitätsspalte, weil die eigene Evaluation sie als unzuverlässig zeigt. Icons entfallen. Die Badge-Farben wurden nach Berechnung der Kontrastverhältnisse auf WCAG AA nachgeschärft.
- Belege: `eee8460`, `15a4522`

### 2026-04-03 Session 21: Scope-Bereinigung, GT-Review-Workflow, Signal-Precision

- Befund: Kein Objekt hatte `gt_verified`, die CER-Zahlen beruhten auf Agent-Schätzungen. Gegen agent-verifizierte Objekte gemessen hatten `page_image_mismatch` und `page_length_anomaly` volle Precision, `language_mismatch` die Hälfte und `duplicate_pages` keine, weil Korrekturfahnen physisch denselben Text zweimal enthalten und Register wiederholte Köpfe haben.
- Entschieden: Prompt-Ablation, Nondeterminismus-Test, Provider-Vergleich und die TEI-Erzeugung fallen aus dem Projekt. `duplicate_pages` zählt nicht mehr zu `needs_review`. `gt_verified` wird als oberste Stufe implementiert, `/api/edit` sichert den Originaltext für die CER-Berechnung.
- Korrigiert: Der Eintrag nannte die Precision-Evaluation „Quality-Signals v1.6“. Im Code heißt v1.6 die Umschlag-Ausnahme vom 2026-06-10. Der Eintrag trug außerdem Kontext und Statistik von Session 20b.
- Belege: `789bc57`, `52b8090`

### 2026-04-02 Session 20b: Korrespondenzen-Massenbatch

- Befund: `run_batch()` hatte keine Fehlerbehandlung um `transcribe_object()`, ein einzelner Fehler beendete den Batch lautlos. Die scheinbare Diskrepanz zwischen Backup-Objekten und Ergebnissen ging auf mitgezählte Konsensus-, Pro- und Layout-Dateien zurück.
- Entschieden: try/except mit Logging, der Batch läuft über Einzelfehler hinweg.
- Belege: `dcfaa23`

### 2026-04-02 Session 20: Edit-Tracking, Agent-Verifikation, Phase A Truncation-Fix

- Befund: Agent-Korrekturen überschrieben den Originaltext ohne Spur. Vier große Objekte hatten nur wenige ihrer Bilder transkribiert. Fraktur-Fehler sind häufiger als angenommen, mit Nonsens-Halluzinationen und falschen Eigennamen.
- Korrigiert: Phase A fand die Ursache der Truncation. Zuerst dem Chunking zugeschrieben, war sie die Voreinstellung `--max-images 5` in `run_sample_batch.py`. `diagnose_truncation.py` bestimmte die betroffenen Objekte, die Voreinstellung steht auf 0, und `transcribe.py` speichert `metadata.input_image_count_total`.
- Entschieden: `edit_history` auf Seitenebene hält jeden Originaltext vor einer Korrektur fest. Verworfen: DWR als Signal, weil es mit der Qualität nicht korreliert (rho=0.05, F1=0.20). Verworfen: Fraktur-Post-Processing zur Autokorrektur, weil es nur 38 % Precision erreicht. Es taugt allenfalls zum Flagging.
- Belege: `bd532e8`, `dcfaa23`, `fff0b5b`

### 2026-04-02 Session 19: Fehlermuster bei Kurrent

- Befund: Häufigste Fehlerquelle sind Kurrent-Verwechslungen (h/I, n/u, r/v, L/B, St/H, f/s), besonders bei hastiger Schrift. Gemini erfindet echte Wörter statt `[?]` zu setzen, in Session 8 beobachtet und hier quantifiziert, sodass `marker_density` als Signal nahezu wertlos ist. Auf Adressseiten halluziniert das LLM ein „An“. `duplicate_pages` schlägt bei Doppelaufnahmen mit und ohne Farbskala falsch an.
- Geändert: [[transcription-verification]] §9.
- Belege: `a1f7f46`

### 2026-04-02 Session 18: Agent-Verifikation als eigene Stufe, CER-Baseline

- Befund: Fraktur zeigt systematische f/s-Verwechslungen, tabellarisches Material ordnet Werte falschen Zeilen zu.
- Entschieden: `agent_verified` wird eine eigene Review-Stufe zwischen menschlicher Freigabe und Ungeprüft, mit Prüfmodell und Fehlerzahl als Metadaten. Approve und Edit schreiben über die API statt nur in `localStorage`.
- Geändert: `reports/cer-baseline-report-2026-04-02.md`.
- Belege: `791806b`, `0c5cd1c`, `fedf172`, `ed43661`, `8925a2f`

### 2026-04-02 Session 17: Chunking, Objekt-Prompts, Review-Server

- Befund: Viele Objekte hatten weniger Bilder verarbeitet als vorhanden, weil das API-Kontextlimit bei vielen hochaufgelösten Bildern greift. Die VLM wendet Tabellenanweisungen inkonsistent an.
- Entschieden: Objekte über 20 Bilder werden in Chunks transkribiert und gemergt. Ein optionaler Objekt-Prompt überschreibt den Gruppen-Prompt. Strukturrekonstruktion gehört in Layout-Analyse und TEI-Export. Die Pipeline-JSONs sind die einzige Quelle der Wahrheit, `localStorage` ist keine Datenquelle, deshalb schreibt `serve.py` direkt.
- Belege: `f1c6702`, `74c8d2b`, `d063211`

### 2026-04-02 Sessions 15–16: Wissensbasis im Frontend und Review-Write-Back

- Entschieden: Die Wissensdokumente werden zur Build-Zeit zu HTML gerendert und als eine `knowledge.json` ausgeliefert, damit die App ohne Laufzeitabhängigkeit auskommt und Wikilinks beim Build aufgelöst sind. `import_reviews.py` schreibt Frontend-Exporte zurück, der Review-Status wird dreistufig.
- Belege: `3486d89`, `32ae27f`, `e2a0b98`

### 2026-04-02 Session 14: Modellkonsensus-Metriken v2 und GT-Pipeline

- Befund: Die CER-Metrik allein stufte die meisten Paare als divergent ein, vor allem wegen Lesereihenfolge und Seiten-Halluzination. Korrekturfahnen sind unproblematisch, Korrespondenzen bleiben schwer. Das LLM transkribiert durchscheinenden Rückseitentext.
- Entschieden: `word_overlap` als reihenfolgeunabhängige Metrik und eine vierstufige Klassifikation. Gemini Pro wird drittes GT-Modell statt Claude, weil kein Providerwechsel nötig ist. Der Pilot mit fünf Seiten entfällt, weil Konsensus-Validierung und GT-Pipeline seine Fragen beantworten. Die Bleed-Through-Regel steht im System-Prompt, damit der Text gar nicht erst entsteht.
- Korrigiert: Session 7 hatte Claude Sonnet als zweites Modell vorgesehen.
- Belege: `823717c`, `e7f0238`, `0580133`, `f2a1276`

### 2026-04-01 Session 13: Qualitätsinfrastruktur und Modellkonsensus statt manueller GT

- Befund: Die Signale fingen Sammlungseigenschaften wie leere Rückseiten und Cover statt Fehler. Logprobs sind für Flash Lite Preview nicht verfügbar.
- Entschieden: Modellkonsensus mit drei Modellen statt manueller Ground Truth. DWR wird ergänzendes Signal. Pseudo-Perplexity wird verschoben, weil die Abhängigkeit zu schwer ist.
- Korrigiert: Die Rolle des Modellkonsensus als GT-Ersatz gilt seit Session 23 und der Kuratierung vom 2026-10-28 nicht mehr.
- Belege: `19d4177`, `56f249c`

### 2026-04-01 Sessions 11–12: Verification-by-Vision und DIA-XAI-Integration

- Befund: Der direkte Bild-Text-Vergleich durch einen Agenten liefert umsetzbare Fehlerbefunde. Drucktext ist korrekt, Handschrift gut, Korrekturen und Vermerke schwach. Objekte mit vielen Bildern erzeugten leere Ergebnisse.
- Entschieden: Verification-by-Vision wird der stärkste Verifikationsansatz des Projekts. DIA-XAI wurde als Aggregator über EQUALIS konzipiert, ein Stand, den der Eintrag vom 2026-07-30 ablöst.
- Geändert: [[transcription-verification]].
- Belege: `8cc9302`, `10a48d1`, `0a89a9a`

### 2026-04-01 Sessions 8–9: Selbstkritische Review der Wissensdokumente

- Befund: In einem Testbestand von rund 57.000 Zeichen standen zwei Marker, `marker_density` funktioniert als Signal nicht. Die Signale flaggten die meisten Objekte, überwiegend wegen normaler Leerseiten. Strukturelle Prompt-Anweisungen wirken, Vorsichtsanweisungen zum Setzen von Markern werden ignoriert. Die Sessions 8 und 9 hielten denselben Befund zweimal fest.
- Entschieden: Die Schwellen werden nach dem Pilot kalibriert, das Prompt-Experiment gewinnt an Gewicht.
- Belege: `7c80df3`

### 2026-04-01 Session 7: Gruppenabdeckung 9/9

- Befund: Fraktur funktioniert. Das Konvolut `o_szd.277` lieferte das erste Ergebnis unter `high`.
- Entschieden: Gruppe G (Konvolut) wird nachgereicht. Pilot vor vollem GT-Sample, `quality_signals` sofort, Cross-Model mit Agreement zuerst und Claude Sonnet als zweites Modell (korrigiert in Session 14).
- Belege: `1a092c5`, `9b8be4c`, `2d216be`

### 2026-04-01 Session 6: Single-Page-App und Verifikationskonzept

- Befund: 12/12 "high confidence", fast keine Marker. VLMs überschätzen ihre Leistung systematisch, stärkere Metriken sind nötig. Marker-Dichte ist allenfalls ein positives Signal.
- Entschieden: Das Frontend wird eine Single-Page-App mit getrenntem Katalog und nachgeladenen Sammlungsdaten im SZD-Design-System. Das Verifikationskonzept arbeitet mit drei Ebenen (Marker, Selbsteinschätzung, Textstatistik). `Plan.md` wird einzige Wahrheitsquelle für den Projektstand.
- Belege: `c45af9e`, `cd5f042`, `2cea998`

### 2026-03-31 Sessions 4–5: gemeinsame Konfiguration und Batch-CLI

- Befund: Der Kontext lässt sich zuverlässig aus der TEI ableiten. Die Backup-Verzeichnisse sind für die Object Discovery zuverlässiger als die TEI, weil dort PIDs fehlen.
- Entschieden: Eine gemeinsame `config.py` beseitigt Drift zwischen Skripten. `resolve_group()` prüft die Klassifikation vor dem Objekttyp. ASCII-Ausgaben vermeiden Encoding-Fehler unter Windows.
- Belege: `0152bae`, `a6ecdaf`, `4052532`

### 2026-03-30 Sessions 2–3: TEI-Analyse, Prompt-Schichten, Gruppen

- Befund: GAMS-URLs funktionieren als direkte Bildquellen. Die Korrespondenzen-TEI hat Verzeichnischarakter, Metadaten kommen aus dem Backup. Erwin Rieger ist mit 225 Registerblättern die zweithäufigste Hand in der Aufsatzablage. Alle Testobjekte kamen mit `high` zurück (7/7).
- Entschieden: Ein dreischichtiges Prompt-System aus System-Prompt, Gruppen-Prompt und Objekt-Kontext aus der TEI. Die Gruppen A–E entstehen aus der Sammlungsanalyse, F, H und I folgen in Session 3. Gruppe G wird aufgeschoben, weil zu wenige und zu heterogene Objekte vorliegen. Zeitungsausschnitte brauchen einen eigenen Fraktur-Prompt.
- Geändert: [[data]] Abschnitt zu den Gruppen.
- Belege: `913fb40`, `a8bb225`, `0b6ac2c`

### 2026-03-30 Session 1: Projektplanung

- Entschieden: Gemini 3.1 Flash-Lite transkribiert, weil es günstig ist (0,25 USD je 1M Input-Token), schnell, mit 1M-Token-Kontext und multimodal, und einen Kosten-Qualitäts-Vergleich zwischen Providern erlaubt. Konfidenz ist kategorial statt numerisch, weil LLMs Qualität nach der Erfahrung aus coOCR HTR nicht zuverlässig numerisch einschätzen.
- Belege: `e4b9fca`
