---
title: "TEI-Arbeitsfassung"
aliases: ["TEI-Arbeitsfassung", "candidate-v13"]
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
  - "[[data]]"
  - "[[teicrafter-integration]]"
---

# TEI-Arbeitsfassung des SZD-Bestands

Prüfung der Scanabdeckung, Aufbau und Leserunden der isolierten TEI-Arbeitsfassung, ihre Wiederholung und der Offline-Export. Die Arbeitsfassung liegt außerhalb des Repositorys und ist redaktionell nicht freigegeben. Für das jüngste Verfahren gilt der Abschnitt zur Bildprüfung der Notizbücher und des Typoskripts.

## Nachgezogener Export zu o_szd.2215

Das Page-JSON und beide TEI-Fassungen geben die in der gespeicherten Transkription korrigierte Lesung „Uhu“ auf Scan 1 wieder. Der Export übernimmt den historischen Objektstatus `approved`. Er dokumentiert in diesem Fall die Prüfung des gedruckten Textes. Die reproduzierte Manuskriptstelle enthält weiterhin unsichere und durch die Abbildung verdeckte Partien. Die angereicherte TEI weist solche Stellen mit `<unclear>` und `<gap>` aus. Beide TEI-Kopfzeilen kennzeichnen ihn als überlieferten Status und weisen den Geltungsbereich in einer Anmerkung aus. Für eine Referenz auf Zeichenebene zählt die tatsächlich geprüfte Textregion.

Der Nachlauf vom 29. November 2026 verwendete einen Arbeitsstand der [Transkription](../results/aufsatzablage/o_szd.2215_gemini-3.1-flash-lite-preview.json) mit der SHA-256 `93d60618e3096ff1395cc92813864f894b1d70e5b9c4b577d2864eda727be5b9`. Die versionierte Datei wurde danach geändert (`d5bbb55c`). Das [Page-JSON](../results/aufsatzablage/o_szd.2215_page.json) besteht die Prüfung gegen Page-JSON 0.2. Die [Basis-TEI](../results/aufsatzablage/o_szd.2215.tei.xml) und die [angereicherte TEI](../results/aufsatzablage/o_szd.2215.enriched.tei.xml) bestehen TEI All 4.11. Die bereits veröffentlichten Seitennotizen bleiben im Page-JSON erhalten. Neuere interne Arbeitsnotizen verbleiben im Quellstand.

Die beiden Exporter wenden diese Regeln auch bei erneuten Läufen an. Die [Objektmetadaten](https://github.com/chpollin/szd-htr-ocr-pipeline/blob/main/pipeline/export_metadata.py) geben für o_szd.2215 die bereits veröffentlichten Seitennotizen vor. Sobald weitere Notizen zur Veröffentlichung freigegeben sind, werden sie dort der jeweiligen Seitenzahl zugeordnet. Ein SHA-256-Fingerabdruck der Seitenzahlen und Transkriptionen in ihrer gespeicherten Reihenfolge bindet die Angabe zum historischen Geltungsbereich an diese Fassung. Bei abweichendem Text weist die TEI darauf hin, dass für die vorliegende Fassung kein Geltungsbereich der gespeicherten Freigabe belegt ist. Als Rechteangabe übernehmen die Exporte den Rechteinhaber, den GAMS im METS nennt. Ohne diese Angabe bleibt das Feld leer. Der [Regressionstest](https://github.com/chpollin/szd-htr-ocr-pipeline/blob/main/tests/test_export_2215.py) führt die Exporte für o_szd.2215 und ein Kontrollobjekt je zweimal in einem temporären Verzeichnis aus. Beide TEI-Fassungen von o_szd.2215 stimmen mit den versionierten Fassungen überein. Im Page-JSON hängt allein der Exportzeitstempel vom jeweiligen Lauf ab.

## Korpusweite Prüfung der Scanabdeckung

```sh
python pipeline/audit_scan_inventory.py --backup BACKUP --tei-schema SCHEMA --output BERICHT
```

Der Bericht bestimmt die erwarteten physischen Scan-IDs aus den METS-Quelldateien und gleicht sie mit der lokalen Bildliste ab. Bei fehlender METS-Datei werden bekannte lokale Bilder als eigener Nenner ausgewiesen. Katalogobjekte ohne lokales Backup behalten den Status eines unbekannten Seitennenners. Das Inventar zählt fehlende HTR- und Page-JSON-Seiten, Platzhalter, fehlende oder abweichende Faksimilebindungen und unlesbare TEI. Ein Eingabefehler erzeugt einen strukturierten Befund und führt zu Rückgabecode 2.

Die Arbeitsliste kennzeichnet physische Scans mit technischen Auffälligkeiten. Die reproduzierbare Kontrollstichprobe aus unauffälligen Seiten ist für die Sichtung am Faksimile bestimmt. Bereits gespeicherte Modell- und Reviewangaben beschreiben den Quellenstand. Eine neue fachliche Beurteilung braucht eine Sichtung der betreffenden Textregion. Für einen Vorher-nachher-Vergleich wird dieselbe Region gegen eine unabhängig erstellte Referenz gemessen. Der Bericht sichert Dateihashes der geprüften Eingaben und des verwendeten Schemas, wenn eines angegeben ist.

## Lokale SZD-Arbeitsfassung und Gegenprüfung

Eine PID bezeichnet im Arbeitsbestand eine Prüfeinheit. Zwei PIDs können dieselbe Bildfolge haben. Ein Bild kann ein bereits erfasstes Blatt mit Farbkarte zeigen. Für Aussagen über Stücke, Textseiten oder Geschäftsvorgänge muss die Redaktion diese Beziehungen jeweils gesondert beurteilen.

Das vor der Bewertung festgelegte lokale `protocol-v1.md` definiert die Einheiten. Die Vereinigung aus numerischen Objekt-PIDs im Katalog und physischen METS-Objekten bestimmt den Arbeitsrahmen. Die Einträge in `manifest.json` unterscheiden Katalogbezug, Bildquelle, Header und Body. Hilfskennungen unter `aliases`, frühere Ingest-Kennungen unter `legacy` und Beschreibungen ohne gezielte PID unter `unassigned_descriptions` gehören in getrennte Prüfungen. Die Ablage `autographen` enthält hier Altmann-Korrespondenz. Für SZDAUT fehlt eine gesicherte Brücke zwischen den lokalen Beschreibungen und den Bildobjekten. Die Identität einer Aufnahme allein entscheidet keine Stückidentität.

### Editionsregeln

Der Katalog aus `chpollin/SZD` bestimmt den Header, für den Prüfstand vom 12. Dezember 2026 in Commit 21da2ddb. Führend ist heute der Zweig `master`, der diesen Commit enthält. Den bereits übernommenen Body bestimmt der importierte Editorstand. Fehlt dieser, dient die eingefrorene Basistranskription als Arbeitsquelle. Abweichende Prüfkopien bleiben eigene Zeugen. Bei mehreren Beschreibungen werden nur nach Ausschluss von Datensatzkennung, Kommentaren und Formatierungsleerraum gleiche Header übernommen. Unvereinbare Angaben bleiben nebeneinander nachgewiesen. Die abgetrennte TEI verweist für Beziehungen zu anderen Katalogeinträgen auf die zugehörige Datei und deren ID.

- Für Briefe und Konvolute sind Absender, Empfänger und Beilage am Stück zu prüfen. Aus einem Registereintrag über mehrere Stücke folgt keine individuelle Rolle. Für Altmann sind eingeschobene Fragmente und wiederholte Aufnahmen besonders zu prüfen.
- Bei Aufsätzen und Werken sind Druckseite, Spalte, Manuskriptblatt und zusätzliche Aufnahme auseinanderzuhalten. Die Auszeichnung `lb` setzt einen beobachteten Zeilenwechsel, `add` einen erkennbaren Zusatz voraus. Bei Belegen aus Geschäftsdokumenten muss die Zuordnung einer Zahl zu einer Zeile erhalten bleiben.
- Die diplomatische Lesung bleibt erhalten. Ergänzte Jahrhunderte stehen als unsichere Normalisierung neben der sichtbaren Kurzform. `unclear` hält eine fragliche Lesung fest. `gap` bezeichnet unter anderem fehlende Transkription oder unklare Zuordnung. Ein leerer Textabschnitt beweist kein leeres Blatt. Auch die Zählung textloser Seiten ohne `gap` umfasst explizit mit `space` gekennzeichnete Flächen.
- Die Editorregeln in `szd-teiCrafter/knowledge/annotation.md` unterscheiden Personen, Körperschaften, Orte und Daten. Werkbezüge und Briefrollen benötigen eine gesonderte Prüfung. SZDSTA bezeichnet Aufbewahrungsinstitutionen. Namen im Text und ihre Normalformen werden getrennt geprüft. Bei zweifelhafter Identität bleibt die Markierung ohne Verweis. Für Datierungen gilt die Datumsgrundlage der jeweiligen Quelle. Eine Datierung der Katalogbeschreibung darf nicht ungeprüft auf eine erwähnte Handlung übergehen.

### Wiederholung

Die privaten Eingaben und Ergebnisse liegen im Nachbarordner `szd-tei-review-20261212`. Die Verfahren schreiben neue Ergebnisdateien exklusiv. Für eine Wiederholung einen getrennten Standort mit derselben relativen Struktur und den geprüften Lesungen `reading-1338.xml` und `reading-3528.xml` verwenden. Der Stand der Arbeitskopien und die ursprünglichen Prüfsummen gehören zur Reproduktion. Die Skripte laufen aus dem Repository mit Python 3.11, lxml 5.3 und SaxonC-HE 13.1. Der Editor benötigt seine lokalen Playwright-Testabhängigkeiten.

1. `pipeline/audit_scan_inventory.py` mit dem TEI-All-RNG unter `szd-teiCrafter/docs/core/schemas/tei-p5-4.11.0` und Ausgabe `inventory.json` prüft die Ausgangsbestände. Die bekannten Befunde ergeben einen Fehlerstatus. `freeze_tei_inputs.py` sichert Hashes und Git-Stände. `tei_ingest_sources.py` erfasst Ingest-Listen. `audit_tei_layers.py` prüft die getrennten Fassungen. Die eingebetteten Regeln werden über `tei_embedded_rules.py` für genau diese RNG-Prüfsumme ausgewertet. Das projektspezifische ODD bleibt ausständig.
2. `build_tei_review.py` erzeugt candidate-v3. Danach `validate_tei_review.py` und `tei_review_report.py` mit dem jeweiligen Kandidatenordner als Argument aufrufen. `tei_scan_witnesses.py` sucht gleich lange Bildlisten mit paarweise identischen Bytes an allen bereits belegten Positionen. Nur übereinstimmende Alternativfolgen dienen zur Ergänzung. `build_tei_review.py --alternate` erzeugt candidate-v4. Beide Prüfschritte wiederholen. Die Ergänzungen sind begründete Zuordnungsvorschläge. Gleiche Längen und gemeinsame Teilfolgen garantieren keine korrekte Zuordnung der vorher fehlenden Bilder.
3. `check_review_overlap.py` prüft Bytegleichheit. `check_review_authorities.py` ermittelt GND-Treffer je Rolle und Vorschläge für abweichende Aufbewahrungsorte. Die direkten SZD-Kennungen stehen in `validation-v2.json`. Der Namenssuchlauf gibt mögliche Erwähnungen mit Position im normalisierten Seitentext zurück. Er ist auf mehrteilige Zeichenfolgen begrenzt und keine vollständige Annotation. Vollständige unabhängige Referenzen für Fehlerraten nach Annotationstyp, Zuordnung und Normalisierung fehlen.
4. `node pipeline/edition/check_review_editor.mjs ../szd-tei-review-20261212/candidate-v4 --interactive` öffnet die isolierte Arbeitsliste. Ein lokaler Browserkontext stellt die Dateien und Bilder bereit und blockiert externe Zugriffe. Ohne den Schalter laufen die Verweisprüfung und der Browserdurchlauf mit Download und erneutem Öffnen. Ein zusätzliches Leerzeichen am Dateiende prüft Byteerhaltung. Für einen exportierten Einzeltext bleiben die relativen Pfade an den Paketstandort gebunden. Der Test lässt den produktiven Editor und seine Arbeitsliste unverändert.
5. `compare_edition_snapshots.py` trennt die Populationen unter `scopes` und dokumentiert Abweichungen je Kennung unter `differences`. Hersch und SZD sind Ausgangsprojekte der Agentic Edition Pipeline. Wiederverwendbar sind Inventar, Hashprüfung, XML-Validierung und Verweiskontrolle. Eingangsformat, Layout, Bildordnung, Editionsprofil und Rollenentscheidungen bleiben bestandsabhängig. Der historische Vergleich und der neuere Hersch-Checkpoint sind verschiedene Versionen. Das Verfahren misst weder eine vollständige Ausführung der späteren Vorlage noch Arbeitszeit oder vergleichende Erkennungsqualität.

### Fortsetzung mit candidate-v6

Die damalige Prüffassung candidate-v6 baut direkt auf candidate-v4 auf. Für die spätere Folge siehe [[tei-working-edition#Bildprüfung der Notizbücher und des Typoskripts]]. Den Zwischenstand candidate-v5 wegen der übernommenen Kennung im Textkörper von 1475 und der irreführenden Bildbindung bei 672 nicht zur Auswertung verwenden. Eine weitere Ansicht desselben Blatts kann eine eigene Bildposition belegen, auch wenn sie keinen eigenen Seitenwechsel erhält. Der Abgleich mit dem SIDE-Katalog in `stage-comparison-v3.json` bezieht sich weiterhin auf v4.

- `check_review_images.py` dekodiert die eingebundenen v4-Dateien in reduzierter Auflösung. `triage_unread_scans.py` prüft die Positionen der v4-Entwürfe ohne Text mit lokalem Tesseract und englischem Sprachmodell. Die Ausgabe dient allein der Suche. Auch eine leere Ausgabe lässt den Bildinhalt offen. Für Fraktur, Handschriften und mehrsprachige Texte eignet sich dieser Lauf nicht als Referenz.
- `refine_tei_review.py` erzeugt candidate-v6. Die Anfangslesungen behalten eine Lücke für den restlichen Text. Bei 2376 steht die gedruckte Jahreszahl im bibliografischen Hinweis. Bei 3450 beruht das ergänzte Jahrhundert auf der Katalogdatierung. Die Anrede allein entscheidet keine Personenidentität. Die vorläufige Lesung von 1475 folgt den gleichen Aufnahmen wie 1338. Beide bleiben getrennte Prüfeinheiten.
- `validate_tei_review.py` und `tei_review_report.py` mit dem Ordnerpfad von v6 erneut ausführen. Für `check_review_overlap.py` und `check_review_authorities.py` den Ordnernamen `candidate-v6` als Argument angeben. `review_open_positions.py` verbindet die Lücken mit Dekodierbefunden, OCR-Status und Zuordnungsvorschlägen. Der Browseraufruf oben verwendet für die aktuelle Fassung den Pfad `../szd-tei-review-20261212/candidate-v6`.
- Die redaktionelle Prüfung beginnt bei `open-positions.json`. `unavailable` umfasst fehlende und beschädigte Bildpositionen. `damaged` ist die Teilmenge der beschädigten Dateien. `comparison_only` verweist auf Aufnahmen eines anderen Objekts, die für den Vergleich infrage kommen. `reading-leads.json` enthält weitere Lesungen zu identischen Bilddateien mit Quellkennung und Seitenposition. Sprachhinweise sind dort als Platzhalter markiert. Keine dieser Lesungen wird allein aufgrund gleicher Bildbytes als bestätigt behandelt.

### Bildlektüre ab candidate-v7

Der Einstieg ist `page-evidence.json`. Die Gruppen beziehen sich auf v6. Sie trennen Entwürfe ohne Text, solche mit Text und mindestens einer Lücke oder leeren Seite sowie die übrigen Entwürfe. Der TEI-Befund gilt für die neue Fassung. Die METS-Rolle beschreibt die Katalogisierung, das Feld scan nur den Bildbefund der jeweiligen Runde. Eine ungelesene Position bleibt offen. Eine verdeckte Seite ist nicht leer. Die unabhängigen Lesungen stammen von Agenten. Die fachliche Abnahme steht aus.

Für v7 zuerst `continue_tei_review.py` ausführen, dann dieselben Prüfungen wie für v6 mit dem neuen Ordner und zuletzt `review_open_positions.py candidate-v7` und `review_page_evidence.py`. In der offenen Liste sind beschädigte und fehlende Bilder ab v7 disjunkt. Die Rasterprobe vergleicht ausgewählte Paare in voller Auflösung samt Abmessungen und Orientierung. Sie ist keine vollständige Dublettensuche.

### Zweite Leserunde und Quellenkontrolle

Die zweite Leserunde liegt in candidate-v9. Der erste Durchgang v8 bleibt als Vergleich erhalten. Beide verwenden v7 und die private, über SHA-256 gebundene Lesedatei `../szd-tei-review-20261212/readings-v8.json`. Sie enthält auch die Entscheidungen zu durchscheinender Schrift und Seiten ohne erkennbaren eigenen Text. Diese lokale Datei gehört zum Forschungsbestand. Ohne sie lässt sich der Lauf allein aus dem Repository nicht wiederholen. Die Skripte erstellen nur neue Zielordner.

1. `apply_scan_readings.py` prüft die Ausgangsfassung, die Einzelbilder und die Folge der französischen Abschriften. Lesungen bleiben vorläufig. `reading_batch` identifiziert bei jeder übernommenen Seite die Bilddatei und die Herkunft. Die übrigen Seiten behalten ihre eigene Fassung.
2. Die Strukturprüfung, den Bericht und die Verweisprüfungen wie bei v6 ausführen. Für `review_page_evidence.py`, `review_open_positions.py` und `check_sent_controls.py` jeweils den Ordnernamen `candidate-v9` angeben. Der Editor benötigt den relativen Pfad. Die TEI-Prüfung benötigt SaxonC-HE 13.1. Die Proben sichern den Export eines geänderten Dokuments und die ersten verfügbaren Bildwechsel.
3. Wiedereinstieg über `page-evidence.json` nach v6_group, Objekt und Bildposition. Zuerst scan gleich not_inspected_here mit tei gleich gap, empty oder partial prüfen. Bei no_pb die Zuordnung zusätzlicher Ansichten gesondert klären. Bei text_present bleibt der Vergleich mit dem Bild erforderlich. Für weitere Lesungen die Ausgangsfassung festhalten und einen eigenen Folgeordner verwenden.

Die Abfrage in `check_sent_controls.py` erfasst Angaben innerhalb von correspAction mit type sent. Bei 843 ist Napoli Teil der Empfängeranschrift. Die Datierung des früheren Schreibens im Betreff ist vom Briefdatum zu unterscheiden. Bei 937 verdecken Streifen die Adresse teilweise. Die Ziffern im Feld für den Stempelort erlauben keine Ortszuordnung. Eine Adresse unter sent allein beweist weder einen Fehler noch den Absendeort. Die fünf Fälle verschiedener Datumsgenauigkeit stehen bereits in den zugeordneten Originalkatalogen. Ein Tagesfilter kann deshalb vor jedem Modelllauf abweichen. Ob eine technische Vorgabe den ersten Tag ergänzt hat, bleibt offen.

### Abgleich der Textzeugen und Bildfolgen

Der Quellenabgleich in candidate-v12 beruht direkt auf v9. V10 und v11 bleiben als Zwischenstände der Gegenlesung erhalten. Die Zähleinheit ist eine Bildposition innerhalb einer PID. Das Verfahren prüft zuerst, ob eine ältere Lesung vorhanden ist. Die Zuordnung zum Bild folgt aus Blattfolge, sichtbarer Paginierung und Textvergleich. Ein gleicher Dateiname oder dieselbe Modellseitennummer allein genügt dafür nicht.

1. `pipeline/edition/reconcile_witnesses.py` liest die eingefrorene v9-Fassung, prüft die TEI-Dateien und bildet Prüfsummen der verfügbaren Bilder. `../szd-tei-review-20261212/witnesses-v9b.json.gz` enthält für jede Position die Verweise auf ältere Lesungen. Die Felder in `witnesses` sind Dateiindex, Fundstelle, Länge und SHA-256 des Textes nach Vereinheitlichung der Leerzeichen, Bildverweis, Art der Zuordnung und Quellenstatus. Die Originaldateien und Git-Objekte bleiben für den Wortlaut erforderlich. Unterschiede in der Auszeichnung können verschiedene Textprüfsummen ergeben.
2. Der Abgleich erfasst lokale Modellantworten, Varianten und Bearbeitungsverläufe, Page JSON, PAGE XML, frühere TEIs, Editorstände, Pilotlesungen, lokale Sicherungsdateien und die erreichbare Git-Geschichte der ausgewählten Verzeichnisse. `files` nennt auch Fehler und dokumentbezogene Prüfvermerke. `outside` zählt Einträge ohne Zielposition, darunter Hilfskennungen. Die beiden historischen XML-Dateien zu 2780 enthalten ein unzulässiges Steuerzeichen. Die Prüfung der bereits reparierten Arbeitsfassung bleibt davon getrennt. Es gab keine Suche in externen Sicherungen.
3. `pipeline/edition/rebind_witnesses.py` erzeugt ausschließlich einen neuen Ordner. `collation.json` verzeichnet je Eingriff die Ausgangsdatei, die Aufnahme und die Herkunft. Für den geprüften Text von 2213 gilt die alte Freigabe nur für die damalige Fassung. V12 ordnet die Druckseiten 67 und 68 den Bildern 3 und 4 zu. Druckseite 66 auf Bild 2 bleibt offen. Bei 351 stehen zwei verschiedene Lesungen unter der alten Nummer 121. Bild 123 zeigt die unterstrichene 62. Die Bindung an das Bild ist hier besser belegt als die Lesung des jiddischen Wortlauts.
4. `pipeline/edition/compare_witnesses.py` vergleicht dieselben Positionen in v9 und v12. Die Auswahl `flagged` bleibt auf v9 fixiert. Sie umfasst dort noch nicht am Bild beurteilte Positionen mit leerem Inhalt, Lücke oder Teillesung. Vier zusätzliche Farbaufnahmen ohne eigenen Seitenwechsel stehen separat in `witness-comparison.json`. `examined` zählt die in der neuen Fassung dokumentierten Eingriffe. Eine Markierung als leer in einem früheren Export ist keine Bildprüfung. Auch ein Text ohne explizite Lücke kann unvollständig sein.
5. Die Prüfungen der zweiten Leserunde mit `candidate-v12` wiederholen. Die Editorprobe umfasst die bisherige Auswahl und alle geänderten Objekte. Ihr Eingriff ist ein Leerzeichen am Dateiende. Sie prüft den Erhalt der XML-Fassung beim Export und Wiederöffnen. Die semantische Prüfung von Registeridentitäten, Lesungen und Eingriffen bleibt Aufgabe der Redaktion.

Für die Fortsetzung zuerst die Quellverweise und den Bildausschnitt prüfen. Bei 939 hat der ältere Parser Fehler hinterlassen, die in der Folgedatei als leere Seiten erscheinen. Bei 3375/2 ist hingegen ein maschineller Text bereits entfernt worden. Das Bild zeigt die durchscheinende Vorderseite. Eine pauschale Rückübernahme würde dort einen Fehler erneut einführen. Die in v12 noch offenen Einfügungsfolgen bei 76 und der Zettel auf 71/48 sind Gegenstand der anschließenden Bildprüfung. Die bisherige Sammlung von Hinweisen über PID-Grenzen bleibt separat.

### Bildprüfung der Notizbücher und des Typoskripts

Die getrennte Arbeitsfassung candidate-v13 setzt auf v12 auf. `pipeline/edition/review_scan_sequence.py` prüft die Ausgangsdateien und Bildprüfsummen. Es schreibt die am Material bestimmten Seitenmengen nach `visual-review.json`. Die Regel für 939 beschreibt die gesichtete Folge und gilt nur für diese Aufnahmeversion. Die Durchsicht der Kontaktbögen, vergrößerten Ausschnitte und Kontrastansichten erlaubt eine vorläufige Einordnung. Sie belegt weder die Absicht, ein Blatt leer zu lassen, noch die vollständige Lesbarkeit. Bei 939/344 steht eigene Handschrift über durchscheinender Maschinenschrift. Auf 427 wiederholt die Aufnahme mit Farbkarte das Bild 425.

Bei 71 gehören die früheren Textabschnitte 36 bis 46 jeweils zum nächsten Bild. Die frühere Lesung 47 bleibt in v12 als Variante zu Bild 46 erhalten. Auf 48 ist ausschließlich der um 180 Grad gedrehte Zettel separat erfasst. Aufnahme 52 zeigt dieselbe Notiz. Bei 76/42, 45, 48, 50 und 52 bis 54 sind einzelne Passagen mit offenen Rändern erfasst. Die historischen Einfügungsketten bleiben im Quellenbestand. Die Bleistiftnotiz auf 51 ist unsicher.

Wiedereinstieg über `candidate-v13/scan-coverage.json`. Die Auswahl `still_unclassified` umfasst die noch ungeklärten Positionen der v12-Prüfliste. Die Kennzeichen `prior_parser_failure` und `literal_marker` beschreiben getrennte, teils überlappende Sachverhalte. Letzteres bezeichnet die Zeichenfolge [?] im Bestandstext. Technische Bildausfälle stehen unter `scan_missing` und `scan_damaged`. Die TEI-Lücken der als beschriftet erkannten Aufnahmen sind weiterhin zu prüfen. Für die Textzeugen die Objektkennung und Position in `witnesses-v9b.json.gz` nachschlagen, für die zwischenzeitlichen Korrekturen in `candidate-v12/collation.json`. Die Validierungsfolge ist dieselbe wie für v12 mit dem neuen Ordnernamen. Der v12-spezifische Vergleich bleibt unverändert.

## Offline base TEI export

Run `python pipeline/export_base_corpus.py INVENTORY TEI_ALL_RNG NEW_DIRECTORY` after the scan audit above. Supply a local TEI All Relax NG schema, for example `schemas/tei_all.rng` from the Agentic Edition Pipeline. The export uses the audited results and the same backup on this machine. It builds a minimal page representation in memory and calls `export_tei.build_tei`. Earlier Page-JSON files, layout zones, entity enrichment and release decisions are outside this export.

Each physical page has a page break. A relative graphic link points to a local image when available. Missing readings, placeholders and ambiguous assignments produce explicit gaps. A catalogue object without a known page sequence has a gap of unknown extent. A stored blank or colour chart with no text stays empty. The manifest records these cases separately, including control character replacements, excluded page numbers, original review status and source and output hashes. Text presence and schema validity say nothing about the correctness of a reading.

The optional `--readings FILE` takes a JSON object keyed by object ID. Each array entry identifies a scan, the source JSON and image SHA-256 values, a unique before string, its replacement and the agent evidence. The export checks those anchors and records the edit in the manifest. It leaves the original transcription unchanged. Only a completed run with its manifest is usable.
