---
title: "Datengrundlage"
aliases: [data-overview, "Datenanalyse"]
project:
  name: "SZD OCR/HTR Pipeline"
  repository: "https://github.com/chpollin/szd-htr-ocr-pipeline"
method:
  name: "Promptotyping"
  url: "https://dhcraft.org/Promptotyping/"
template:
  name: "Vorlage Datengrundlage"
  version: 0.2
  url: "https://dhcraft.org/Promptotyping/promptotyping-document/data"
  alias: "https://dhcraft.org/Promptotyping/#promptotyping-document-data"
status: active
created: 2026-03-30
updated: 2026-12-25
authors: [Christopher Pollin]
type: analysis
related:
  - "[[transcription-verification]]"
  - "[[journal]]"
---

# Datengrundlage: Stefan-Zweig-Nachlass (Literaturarchiv Salzburg)

## Physischer Bestand

Für die isolierte Editionsprüfung gilt der in [[tei-working-edition]] beschriebene Bestand. Die älteren Bestandszahlen unten beziehen sich auf den jeweiligen Pipeline- oder Viewerstand. Für eine Zählung nach Sammlung gilt im Prüfmanifest `collection`. Der Ordner `autographen` enthält Altmann-Korrespondenz. Das Fragment `o_szd.3528` liegt unter `korrespondenzen` und gehört ebenfalls zu Altmann. Der Autographenkatalog SZDAUT bleibt eine eigene Quelle.

Eine identische Bildfolge bei mehreren PIDs kann bereits in den Eingaben vorliegen oder erst durch ergänzte Bilddateien entstehen. Vor jeder Auswertung sind die gemeinsamen Positionen mit `restored` im Manifest abzugleichen. Bei 1338 und 1475 stimmen die Aufnahmen schon vor der Ergänzungsrunde überein. Bei 179, 196 und 197 stammen Ergänzungen aus der Liste von 198. Diese Übereinstimmungen sind als Beleg für die Stückidentität voneinander abhängig.

Lokales Backup unter `SZD_BACKUP_ROOT` (Default `~/Documents/PROJECTS/szd-backup/data/`, relativ zum Home-Verzeichnis). Jedes Objekt liegt als `o_szd.{nr}/metadata.json` + `o_szd.{nr}/mets.xml` + `o_szd.{nr}/images/IMG_*.jpg` vor; die Tabelle zählt Verzeichnisse und Bilder im damaligen Backup. Der Abgleich mit den erwarteten Bildpositionen in [[tei-working-edition]] weist fehlende und beschädigte Dateien gesondert aus. Das Mapping der Unterverzeichnisse auf die internen Sammlungsnamen steht in `config.py` (`COLLECTIONS`). **Fuenf Sammlungen** (autographen seit 2026-06-10, s. Abschnitt 5).

| Sammlung | Backup-Dir | Objekte | Bilder | Volumen | Bilder/Obj (Median) | Bilder/Obj (Max) |
|---|---|---|---|---|---|---|
| Lebensdokumente | `lebensdokumente/` | 127 | 2.879 | 3,5 GB | 3 | 249 |
| Werke | `facsimiles/` | 169 | 7.842 | 9,5 GB | 21 | 341 |
| Aufsatzablage | `aufsatz/` | 625 | 3.844 | 4,8 GB | 5 | 69 |
| Korrespondenzen | `korrespondenzen/` | 1.186 | 4.154 | 5,8 GB | 3 | 151 |
| Briefkonvolute (SZ-AAL) | `autographen/` | 379 | 1.599 | 2,0 GB | 3 | 15 |
| **Gesamt** | | **2.486** | **20.318** | **~25,6 GB** | | |

**Doppelte Seitennummern beim Speichern.** Bei 351 sind die Seitennummern 121 und 161 doppelt vergeben (§9). `pipeline/serve.py` ordnet eine Korrektur deshalb über `page_position` zu und lehnt eine mehrdeutige Seitennummer ohne diese Angabe ab. Die isolierte TEI-Zuordnung in [[transcription-verification]] ändert den Speicherpfad des Viewers nicht.

**Cross-Listing/Deduplizierung:** 34 lebensdokumente-Objekte (o_szd.71, 75–93, 159, 161, 168–181) liegen im Backup zusaetzlich physisch unter `korrespondenzen/` — die Doppelung stammt aus GAMS selbst, nicht aus einem Download-Fehler. Die Spalte **Objekte** zaehlt physische Verzeichnisse (inkl. Doppelungen); die Pipeline (`discover_objects` → `_canonical_collection`, `pipeline/transcribe.py`) dedupliziert TEI-kanonisch, sodass jedes Objekt genau einmal transkribiert wird. Fuenf der 34 (o_szd.76/77/175/176/179) stehen in keiner TEI; der Backup-Tie-Break (`COLLECTIONS`-Reihenfolge, lebensdokumente vor korrespondenzen) ordnet sie lebensdokumente zu — belegt durch Signatur-Kontinuitaet innerhalb der durchweg lebensdokumente-Serien SZ-AAP/L und SZ-AP2/L (SZD-seitige Katalog-Luecke, keine Pipeline-Ambiguitaet). Reihenfolge in `config.py` daher nicht aendern. Regressionstest: `pipeline/test_canonical_collection.py`.

**Kanonische Zahlen** (`python pipeline/transcribe.py --all --dry-run`, Stand 2026-06-10): lebensdokumente 127, werke 169, aufsatzablage 625, korrespondenzen 1.157, autographen 379 = **2.457 Objekte**. Damals transkribiert: 2.451; Restanten: 4 aufsatzablage, 2 autographen (ohne Faksimiles, B3-Re-Export ausstehend). Den aktuellen Stand gibt `docs/catalog.json`.

**Dubletten:** `o:szd.99001` bis `o:szd.99005` sind vorläufige Einträge mit denselben Bildern wie `o:szd.3020`, `3132`, `3144`, `3155` und `3166`, in dieser Reihenfolge. Die Bilddateien sind seitenweise bytegleich (Prüfung vom 2026-12-12, [[journal-archive]]). Sie bleiben im Bestand und zählen in der Gesamtzahl mit. `DUPLICATES` in `pipeline/config.py` führt sie, der Katalog zeigt „Dublette von …“.

**Bildformat:** JPEG, Median 4800 x 7234 px, ca. 1,3 MB/Bild.

### Grosse Objekte (>50 Bilder)

| Sammlung | Anzahl >50 | Groesstes Objekt | Bilder |
|---|---|---|---|
| Lebensdokumente | 17 | o_szd.143 | 249 |
| Werke | 50 | o_szd.948 "Rausch der Verwandlung" | 341 |
| Aufsatzablage | 2 | o_szd.2291 "Salzburg" | 69 |
| Korrespondenzen | 5 | o_szd.75 | 151 |
| Briefkonvolute (SZ-AAL) | 0 | — | 15 |

Werke ist die bildintensivste Sammlung: 38,6 % der Bilder in der obigen Tabelle. Objekte mit >20 Bildern werden gechunkt (Pipeline-Default: 20 Bilder/Chunk).

### Sprachen

Stand 2026-03 (ohne autographen — deren METS-Sprachfeld ist ein Cirilo-Pauschalwert und wird bewusst nicht uebernommen, s. Abschnitt 5):

| Sprache | Objekte | Anteil |
|---|---|---|
| Deutsch | 2.015 | 95,6% |
| Englisch | 54 | 2,6% |
| Franzoesisch | 32 | 1,5% |
| Italienisch | 4 | 0,2% |
| Spanisch | 2 | 0,1% |

## TEI-Metadaten vs. Backup

TEI-XML als primaere Metadatenquelle (vier Sammlungen heruntergeladen am 30.03.2026 von https://stefanzweig.digital/; autographen-TEI lokal generiert). TEI und Backup sind nicht direkt ueber PIDs verknuepft — TEI nutzt Signaturen (z.B. `SZ-AAP/W2.2`), Backup nutzt `o_szd.*`-IDs; Verknuepfung via `pipeline/tei_context.py`.

| Sammlung | TEI-Eintraege | Backup-Objekte | Diskrepanz | TEI-Datei |
|---|---|---|---|---|
| Lebensdokumente | 156 | 127 | TEI +29, davon 13 aus SZ-AAL/L1 bis L13 | `szd_lebensdokumente_tei.xml` |
| Werke | 352 | 169 | TEI +183 (Werkverzeichnis > digitalisierte Faksimiles) | `szd_werke_tei.xml` |
| Aufsatzablage | 624 | 625 | ~1:1 | `szd_aufsatzablage_tei.xml` |
| Korrespondenzen | 723 | 1.186 | Backup +463 (spaetere Digitalisierungen) | `szd_korrespondenzen_tei.xml` |
| Briefkonvolute (SZ-AAL) | 482 | 379 (Stand 2026-06-10) | TEI +103, Nachzug SZ-AAL/B3 (TEI generiert) | `szd_autographen_tei.xml` |
| **Gesamt** | **2.337** | **2.486** | | |

Die korrespondenzen-TEI katalogisiert auf **Konvolut-Ebene** (231 Briefpartner, `o:szd.korrespondenzen.NAME`): `list_tei_objects()` liefert daraus 0 nutzbare Objekt-PIDs (die 723 sind correspDesc-Metadaten ohne `o:szd.N`-PID, kein Parser-Bug). Folge: alle korrespondenzen-Objekte werden ueber den Backup-Tie-Break kanonisiert (s. Cross-Listing oben).

---

## 1. Lebensdokumente

**Quelle:** `data/szd_lebensdokumente_tei.xml` — 156 Eintraege, 133 mit PID. Die Aufstellungen unten zaehlen die 143 Eintraege vom 2026-03-30, vor dem Nachtrag von SZ-AAL/L1 bis L13 (`o:szd.3515` bis `3527`).

### Klassifikationen

| Klassifikation | Anzahl | Anteil |
|---|---|---|
| Verlagsvertraege | 61 | 43% |
| Rechtsdokumente | 21 | 15% |
| Diverses | 14 | 10% |
| Bueromaterialien | 13 | 9% |
| Tagebuecher | 12 | 8% |
| Verzeichnisse | 9 | 6% |
| Kalender | 6 | 4% |
| Finanzen | 4 | 3% |
| Abschiedsbrief | 2 | 1% |
| Adressbuecher | 1 | 1% |

### Sprachen

Deutsch (86), Englisch (23), Franzoesisch (13), Deutsch? (10), unbekannt (7), Italienisch (2), Spanisch (2). Mehrsprachigkeit haeufig implizit: Verlagsvertraege in Sprache des Verlagslands, deutsche Ergaenzungen.

### Objekttypen

| Objekttyp | Anzahl | Transkriptions-Relevanz |
|---|---|---|
| Typoskript | 38 | Maschinenschrift, gut lesbar |
| Typoskriptdurchschlag | 36 | Oft blasser |
| Notizbuch | 12 | Handschrift Zweig, Hauptherausforderung |
| Karte | 8 | Kurztexte, gemischt |
| Manuskript | 7 | Handschrift, variabel |
| Kalender | 6 | Druck + handschriftliche Eintraege |
| Register | 3 | Tabellarisch, handschriftlich |
| Sonstige | ~33 | Druck, Scheckheft, Passkopie, Urkunde, Umschlaege etc. |

### Haende

Stefan Zweig (98), fremde Hand (50), Lotte Zweig (19), Ben Huebsch (5), Eugen Relgis (5), Halfdan Jespersen (3), Lotte Altmann (3), Anna Meingast (2), Friderike Zweig (2).

### Schreibinstrumente

Violette Tinte (Zweigs Standard), Bleistift (Annotationen), Buntstifte (Markierungen), schwarzes/violettes Farbband (Typoskripte), Durchschlagpapier.

### Physische Metadaten in TEI

Pro Objekt: `<material ana="szdg:WritingMaterial">` (Papierart), `<material ana="szdg:WritingInstrument">` (Schreibinstrument), `<extent>` (Blattanzahl), `<measure type="format">` (Masse), `<foliation>`, `<handDesc>`, `<bindingDesc>`, `<accMat>` (Beilagen).

---

## 2. Werke (Manuskripte)

**Quelle:** `data/szd_werke_tei.xml` — 352 Eintraege, 162 mit PID.

### Klassifikationen

| Klassifikation | Anzahl | mit PID | Anteil |
|---|---|---|---|
| Essays/Reden/Feuilletons | 164 | 75 | 47% |
| Biographien | 86 | 26 | 24% |
| Romane/Erzaehlungen | 65 | 32 | 18% |
| Buehnenwerke/Filme | 12 | 0 | 3% |
| Werknotizen | 10 | 9 | 3% |
| Autobiographisches | 8 | 5 | 2% |
| Gedichte | 6 | 3 | 2% |
| Uebersetzungen | 1 | 0 | <1% |

### Sprachen

Deutsch (304), Englisch (27), Franzoesisch (17), Italienisch (2), Jiddisch (1), Spanisch (1). Primaer Deutsch (86%).

### Objekttypen

| Objekttyp | Anzahl | Transkriptions-Relevanz |
|---|---|---|
| Typoskriptdurchschlag | 113 | Maschinenschrift, oft blass |
| Typoskript | 67 | Maschinenschrift, gut lesbar |
| Manuskript | 65 | Handschrift — Hauptherausforderung |
| Korrekturfahne | 43 | Gedruckter Text + handschriftliche Korrekturen |
| Notizbuch | 26 | Handschrift, fliessender Text |
| Konvolut | 24 | Gemischte Materialien |
| Sonstige | ~14 | Umschlaege, Zeitungsausschnitte, Postkarten |

### Haende

Stefan Zweig (193), Lotte Zweig (83), fremde Hand (53), Richard Friedenthal (18), Friderike Zweig (3), Anna Meingast (3).

### Vergleich: Lebensdokumente vs. Werke

| Merkmal | Lebensdokumente (143) | Werke (352) |
|---|---|---|
| Hauptkategorie | Verlagsvertraege (43%) | Essays (47%) |
| Dominanter Objekttyp | Typoskript/Durchschlag | Typoskript/Durchschlag |
| Handschrift-Anteil | 12 Notizbuecher (8%) | 65 Manuskripte + 26 Notizbuecher (26%) |
| Besonderheit | Formulare, Urkunden | Korrekturfahnen (43), Konvolute (24) |
| Sprache | Mehrsprachiger | Primaer Deutsch (86%) |

---

## 3. Aufsatzablage

**Quelle:** `data/szd_aufsatzablage_tei.xml` — 624 Eintraege, alle mit PID. Zweigs persoenliche Sammlung von Presseausschnitten, Registern und Arbeitsmaterialien.

### Klassifikationen

| Klassifikation | Anzahl | Anteil |
|---|---|---|
| Zeitungsausschnitte | 317 | 51% |
| Registerblaetter | 207 | 33% |
| Typoskripte | 56 | 9% |
| Register | 25 | 4% |
| Manuskripte | 7 | 1% |
| Druckfahnen | 6 | 1% |
| Druckschriften | 3 | <1% |
| Korrekturfahnen | 2 | <1% |
| Separatdruck | 1 | <1% |

### Objekttypen

Zeitungsausschnitt (312), Manuskript (213), Typoskript (44), Typoskriptdurchschlag (34), Druckfahne (6), Korrekturfahne (4).

### Sprachen

Primaer Deutsch (599), Franzoesisch (9), Englisch (6), Italienisch (3).

### Haende

Unbekannt (391), **Erwin Rieger** (225 — Zweigs Sekretaer, hat die Registerblaetter angelegt), Lotte Zweig (46), Richard Friedenthal (24), Stefan Zweig (24).

### Besonderheit: Zeitungsausschnitte

312 Zeitungsausschnitte — eigener Dokumenttyp: gedruckter Text in verschiedenen Zeitungsschriften (oft Fraktur), verschiedene Layouts (Spalten, Ueberschriften), teils mit handschriftlichen Annotationen.

---

## 4. Korrespondenzen

**TEI-Quelle:** `data/szd_korrespondenzen_tei.xml` — 723 Eintraege, NUR Korrespondenz-Metadaten (`<correspDesc>`: wer schrieb an wen, wann). Keine physischen Beschreibungen, keine PIDs — daher Kanonisierung ueber den Backup-Tie-Break (s. „TEI-Metadaten vs. Backup").

**Backup-Quelle:** `szd-backup/data/korrespondenzen/` — 1.186 physische Objekte (kanonisch 1.157, Stand 2026-06-10).

### Charakteristika

- Primaer handschriftliche **Briefe** (Zweigs Hand, violette Tinte)
- Groesste Sammlung (kanonisch 1.157 Objekte)
- Keine TEI-Klassifikation — Dokumenttypen aus Titeln ableitbar: Brief, Postkarte, Telegramm, Visitenkarte
- Kontextinformation aus Backup-metadata.json (Titel, Sprache, Bildliste, GAMS-URLs)

### Beispiel-Objekt

```json
{
  "object_id": "o:szd.1079",
  "title": "Brief an Max Fleischer vom 22. Mai 1901, SZ-LAS/B3.1",
  "language": "Deutsch",
  "images": ["5 Bilder, je 4912x7360px"]
}
```

---

## 5. Briefkonvolute (SZ-AAL) — Sammlung `autographen`

**Neu seit 2026-06-10** (Cirilo-Ingest SZ-AAL-2026-06, o:szd.3020–3398). Reines Briefkonvolut-Korpus: Konvolute SZ-AAL/B1–B10, Briefe an/von Stefan und Lotte Zweig. Anzeige-Label im Viewer: „Briefkonvolute (SZ-AAL)" (Arbeitsbegriff, offizielle Benennung wird mit der Erschliessung geklaert).

- **379 Objekte, 1.599 Bilder** (Median 3, Max 15 Bilder/Objekt), ~2,0 GB
- **Immer Prompt-Gruppe I** (Korrespondenz, via `resolve_group()`)
- Backup-Struktur und TEI-Kontextquelle (`data/szd_autographen_tei.xml`, 482 biblFull) werden von `pipeline/import_autographen.py` aus dem Ingest-Staging **generiert** (idempotent re-runnbar)
- **Sprachfeld bewusst leer:** Cirilo setzt pauschal „Deutsch" ins METS (kein Katalogwert, viele Briefe englisch) — der Wert wird nicht in metadata.json/TEI uebernommen, das VLM erkennt die Sprache selbst
- Stand 2026-06-10: 377/379 transkribiert (2 Restanten ohne Faksimiles, quellseitiger B3-Re-Export ausstehend)

- METS liefert GAMS unter `archive/get/{pid}/METS_SOURCE`, der Pfad `{pid}/METS` antwortet mit 404. Die Zuordnung der Scans zu `IMG.n` lässt sich ohne Download prüfen, indem man die Bildmaße im METS mit den lokalen JPEG-Dateien vergleicht.
- Cirilo vergibt die PIDs alphabetisch, L10 steht deshalb vor L2. PIDs der Lebensdokumente L1 bis L13 wurden über `mods:title` zugeordnet, dort steht auch die Signatur.

Details: [[journal-archive]] (2026-06-10 bis 2026-06-21) und Docstring von `import_autographen.py`.

---

## 6. Prompt-Gruppen (A–I)

Master-Tabelle aller 9 Gruppen, abgeleitet aus der TEI-Analyse. Die Belegung je Gruppe steht in `docs/catalog.json` (Feld `group`).

| Gruppe | Name | Quell-Sammlungen | Hauptherausforderung |
|---|---|---|---|
| **A** | Handschrift | LD, W, AA | Kurrent, violette Tinte, Abkuerzungen |
| **B** | Maschinenschrift | LD, W, AA | Typoskripte, Durchschlaege (oft blass), mehrsprachig |
| **C** | Formular/Urkunde | LD | Druck + Handschrift gemischt, tabellarisch |
| **D** | Kurztext | LD | Heterogen, wenig Text |
| **E** | Tabellarisch | LD | Register, Kalender, Verzeichnisse. Registerblaetter der Aufsatzablage mit Objekttyp Manuskript gehoeren zu A |
| **F** | Korrekturfahne | W, AA | Gedruckter Text + handschriftliche Korrekturen |
| **G** | Konvolut | LD, W | Gemischte Materialien, Materialwechsel zwischen Seiten |
| **H** | Zeitungsausschnitt | AA | Gedruckt, Fraktur und Antiqua, verschiedene Layouts |
| **I** | Korrespondenz | K, AAL | Handschriftliche Briefe, Briefkonventionen |

LD = Lebensdokumente, W = Werke, AA = Aufsatzablage, K = Korrespondenzen, AAL = Briefkonvolute (SZ-AAL).

Gruppenzuordnung automatisch via `resolve_group()` in `pipeline/tei_context.py`. Prompt-Dateien: `pipeline/prompts/group_{a-i}_*.md`.

## 7. Haende im Nachlass

| Hand | Sammlungen | Charakter |
|---|---|---|
| **Stefan Zweig** | Alle | Dominant, violette Tinte, lateinisch mit Kurrenteinfluessen |
| **Lotte Zweig** | LD, W, AA, AAL | Zweithaeufigst bei Werken |
| **Erwin Rieger** | AA | 225 Registerblaetter |
| **Richard Friedenthal** | W, AA | |
| **Friderike Zweig** | LD, W | |
| fremde Haende | Alle | Verleger, Behoerden, Sekretaere |

## 8. Nutzen fuer die Pipeline

Die TEI-Metadaten liefern pro Objekt automatischen Kontext fuer den VLM-Prompt (via `pipeline/tei_context.py`):

- **Sprache** → Sprachspezifische Transkriptionshinweise (Kurrent, Akzente, juristische Formeln)
- **Objekttyp** → Prompt-Gruppenzuordnung (Handschrift, Typoskript, Formular etc.)
- **Haende** → Hinweis auf Schriftbild, Multi-Hand-Warnung
- **Schreibinstrument** → Tintenfarbe und Strichstaerke
- **Papierart** → Signalisiert Raster bei kariertem Papier oder Tabellenvordrucken
- **Format/Masse** → Grosse Dokumente (54x38 cm) vs. Karten (12x8 cm)
- **Beilagen** → Eingelegte Manuskripte koennen auf Scans auftauchen

## 9. Seitenadressierung für nachnutzende Werkzeuge

Die übernommene Seitennummer (`page`) ist innerhalb eines Objekts nicht eindeutig. Im Werk `o_szd.351` stehen die Nummern 121 und 161 je zweimal, sowohl in der Ergebnisdatei als auch im Page-JSON (geprüft am 2026-12-10 im Arbeitsbaum). Nachnutzende Werkzeuge brauchen deshalb eine Seitenadresse, die nicht von dieser Nummer abhängt. Das SZD-Leselabor (Repository `szd-needle-lab`, `knowledge/data.md`) führte dafür neben der Nummer die einsbasierte Arrayposition `pagePosition`. Beim Importstand des Leselabors vom 18.09.2026 ließ sich zudem ein Teil der Bildverweise außerhalb der Pipeline nicht laden, insbesondere lokale Dateiverweise. Beide Befunde standen bis zum 2026-12-10 nur im Vault-Projektdokument zu SZD-HTR.
