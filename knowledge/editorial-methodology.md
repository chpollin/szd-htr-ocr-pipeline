---
title: "Editoriales und epistemisches Modell"
aliases: [editorial-model, "Editoriales Modell", "Epistemisches Modell"]
project:
  name: "SZD OCR/HTR Pipeline"
  repository: "https://github.com/chpollin/szd-htr-ocr-pipeline"
method:
  name: "Promptotyping"
  url: "https://dhcraft.org/Promptotyping/"
template:
  name: "Vorlage Domänenwissen"
  version: 0.2
  url: "https://dhcraft.org/Promptotyping/promptotyping-document/domain-knowledge"
  alias: "https://dhcraft.org/Promptotyping/#promptotyping-document-domain-knowledge"
status: active
created: 2026-08-21
updated: 2026-12-25
authors: [Christopher Pollin]
type: concept
related:
  - "[[transcription-verification]]"
  - "[[architecture]]"
  - "[[journal]]"
---

# Editoriales und epistemisches Modell der SZD-HTR-Pipeline

Dieses Dokument haelt die fachliche Synthese zur Rolle des Viewers, zum Status der Transkriptionen und zur Nachvollziehbarkeit agentischer Arbeit. Ein im Juli 2026 verfasstes Manuskript wird seit dem 21. August 2026 nicht eingereicht und liegt seit dem 25. Dezember 2026 nicht mehr im Repository. Seine letzte Fassung steht in der Git-Historie (`feae6dc`, Ordner `paper/`). Seine dauerhaft gueltigen Projekterkenntnisse werden hier und in den jeweils spezialisierten Wissensdokumenten gepflegt.

## Editioneller Status als Objekteigenschaft

Der oeffentliche Viewer erschliesst Faksimiles, maschinelle Transkriptionen, Metadaten und Qualitaetssignale in einer recherchierbaren Oberflaeche. Die im Forschungsmanuskript herangezogene Bezeichnung als Proto-Edition beschreibt diesen Zwischenstand. Sie beansprucht keine einheitliche editorische Reife fuer den gesamten Korpus.

Der Begriff stammt von Vogeler (2022) und bezeichnet dort eine veroeffentlichbare Zwischenform aus archivischer Tiefenerschliessung und Faksimile, die den Anspruch einer kritischen Edition ausdruecklich zurueckstellt. Vogeler (2025) erweitert ihn zur konzentrischen Edition mit fuenf Ringen, naemlich Digitalisierung, Tiefenerschliessung, Protoedition, artifizielle Edition und kritische Edition, die ein Projekt von aussen nach innen durchlaeuft, soweit Mittel und Forschungsinteresse es erlauben. Eine maschinelle Transkription gehoert in den Ring der artifiziellen Edition. Sie sieht aus wie ein edierter Text, beruht aber auf gelernten Wahrscheinlichkeiten. Der gespeicherte Pruefstatus macht je Objekt lesbar, wie weit der Weg nach innen gegangen ist. Die Einordnung in die Ringe ist eine eigene Uebertragung auf dieses Projekt.

Die editorische Reife wird je Objekt im `review`-Block des Ergebnis-JSON festgehalten. `gt_verified` und `approved` bezeichnen menschlich gepruefte Texte, `agent_verified` einen Bild-Text-Vergleich durch einen Vision-Agenten. Freigaben mit `reviewer_recorded: false` zaehlen nicht als menschlich geprueft ([[specification]], Review-Modell). Ein fehlender `review`-Block bezeichnet eine ungepruefte Modelltranskription. `needs_review` priorisiert Objekte innerhalb dieser letzten Gruppe und trifft keine Aussage ueber einen erreichten Pruefstatus.

Der Katalog aggregiert diese Objektzustaende fuer die Curation-Progress-Anzeige. Die Anzeige erzeugt keinen globalen Editionsstatus und berechnet keinen Qualitaetsscore. Damit bleibt sichtbar, welche Teile des Bestands maschinell erzeugt, agentisch gesichtet oder menschlich autorisiert wurden. Die genauen Statusuebergaenge und ihre technische Verankerung stehen in [[transcription-verification]].

## Eine Anwendung in zwei Betriebskontexten

GitHub Pages liefert die Anwendung mit Katalog und Faksimile-Text-Ansicht aus. Dieser Betrieb benoetigt keinen schreibenden Projektserver. Die Faksimiles werden weiterhin aus der GAMS-Infrastruktur geladen.

Dieselbe Client-Anwendung aktiviert im lokalen Betrieb zusaetzliche Editierfunktionen. `pipeline/serve.py` schreibt Korrekturen in die Ergebnis-JSONs und legt vor dem Schreiben eine Sicherungskopie an. Die lokale Dateispeicherung uebernimmt die Persistenz; Git fuehrt freigegebene Aenderungen zwischen Arbeitsstaenden zusammen. Der oeffentliche Viewer ist damit eine funktional eingeschraenkte Auspraegung desselben Artefakts.

## Provenienz als Bestandteil des Datenmodells

Eine Korrektur ersetzt den Maschinenzustand nicht spurlos. Vier Felder halten unterschiedliche Funktionen auseinander.

| Feld | Funktion |
|---|---|
| `transcription` | aktuelle Arbeitsfassung einer Seite |
| `transcription_llm` | unveraenderter Roh-Output des Transkriptionsmodells, beim ersten Edit gesichert |
| `edit_history` | Folge der Aenderungen mit Zeitpunkt, Bearbeiter und Quelle |
| `review` | Pruefstatus und Provenienz auf Objektebene |

Das Datenmodell fuehrt Review-Status, die kategoriale Modellkonfidenz und regelbasierte Qualitaetssignale getrennt. Diese Felder beantworten verschiedene Fragen. Der Status dokumentiert erfolgte Pruefung, die Modellkonfidenz eine Selbsteinschaetzung des Modells und die Signale eine heuristische Triage. Eine Verdichtung wuerde ihre unterschiedlichen Evidenzwerte verdecken.

## Datierung und Modellkontext

Für eine Datierung sind drei Fragen getrennt zu prüfen. Was ist auf dem Blatt zu lesen? Welche Angaben lagen dem Modell schon vor? Welcher unabhängige Beleg stützt eine Ergänzung?

Im Ergebnis-JSON zu `SZ-AAL/B1.124` (`results/autographen/o_szd.3049_gemini-3.1-flash-lite-preview.json`) enthält `context` das Jahr 1941 im Titel und im Datumsfeld. Die Transkription der ersten Seite gibt „6. May“ wieder. Wer das Jahr mit dem Umschlag begründet, muss dessen Zuordnung zum Brief und die Lesung des Poststempels prüfen. Auch dann bleibt offen, worauf die ursprüngliche Katalogdatierung beruhte.

`pipeline/tei_context.py` formatiert die Angaben für den Prompt. `pipeline/transcribe.py` übergibt den Kontext an das Modell und speichert ihn im Ergebnis. Stimmen Modellantwort und mitgegebenes Datum überein, belegt das allein keine unabhängige Bestätigung.

## Wissensarbeit und agentische Arbeit

Die agentische Entwicklung stuetzt sich auf einen versionierten Wissensbestand. `CLAUDE.md` enthaelt die imperativen Arbeitsregeln. `knowledge/` traegt Materialkenntnis, Verifikationsverfahren und Formatspezifikationen. [[plan]] haelt angenommene Arbeit fest, [[specification]] die Entscheidungen, [[journal]] ihre Genese. Diese Trennung macht fachliche Annahmen auffindbar und verhindert, dass eine einzelne Sitzung zum einzigen Speicher einer Entscheidung wird.

Der Agent tritt im Projekt in zwei unterscheidbaren Rollen auf. Als Entwicklungsinstanz erzeugt und veraendert er Pipeline, Interface und Dokumentation. Als Verifikationsinstanz vergleicht er Faksimile und Transkription. Die zweite Rolle schreibt ihren Modellnamen, Befunde und Aenderungsquelle in die Ergebnisdaten. Eine Agentenpruefung bleibt dadurch von menschlicher Autorisierung unterscheidbar.

Ein Modellaufruf liefert keinen lesbaren internen Entscheidungsweg, den Forschende pruefen koennten. Das Repository dokumentiert deshalb die pruefbaren Transformationen um diesen Schritt herum.

| Transformation | Dokumentierter Nachweis | Pruefbarkeit |
|---|---|---|
| Transkription | versionierte Prompts, TEI-Kontext, Modellkennung und Ergebnis-JSON | Output gegen Faksimile und Prompt pruefbar |
| Korrektur | Rohfassung, aktuelle Fassung, `edit_history` und `review` | Aenderung und Urheberschaft rekonstruierbar |
| Export | Page-JSON, PAGE XML, METS/MODS und deterministische Exportskripte | Struktur durch Schema und Tests pruefbar |

### Regeln an mehreren Orten

Eine editorische Regel steht in diesem Projekt im Annotationsprotokoll, in den Prompts, in der Anzeige, in der Normalisierung vor der CER und im TEI-Export. Die Orte liefen unbemerkt auseinander. Drei Gruppen-Prompts schickten Stempel oder Randnotizen in die Notizen, zwei verlangten aufgelöste Abkürzungen, und die im Protokoll vorgeschriebene Form `[Marginalie:] Text` erkannte der Export nicht. Kein Qualitätssignal zeigte das, gefunden haben es das Gegenlesen am Bild und der Abgleich der Prompts mit dem Protokoll. Eine neue Regel gilt deshalb erst als umgesetzt, wenn alle fünf Orte ihr folgen und ein Test mit einem Beispiel aus dem Bestand sie prüft.

Wo eine Regel fehlte, erfand das Modell eigene Formen. In manchen steckt Text vom Blatt. Ein automatisches Ersetzen hätte ihn mit entfernt.

## Erkenntnisgrenzen der Qualitaetsmessung

Regelbasierte Qualitaetssignale messen Auffaelligkeit. Cross-Model-Konsensus misst Uebereinstimmung. Beide Verfahren koennen plausible gemeinsame Fehllektuerungen uebersehen. Eine Agentenpruefung erhoeht die Evidenz, erreicht aber nicht den Status einer menschlichen Pruefung.

Auch die aus Korrekturen berechnete Character Error Rate hat eine begrenzte Reichweite. Die pruefende Person sieht die Modelltranskription vor dem Faksimile und kann dadurch an plausible Lesarten gebunden werden. Der Review-Bestand folgt editorischen Prioritaeten und bildet keine Zufallsstichprobe. Ein niedriger Aggregatwert kann zudem systematische Normalisierungen verdecken, die fuer eine diplomatische Transkription relevant sind. Messwerte und offene methodische Gegenmassnahmen stehen in `reports/cer-baseline-report-2026-04-02.md`.

## Dauerhaftigkeit und Abhaengigkeitsgrenze

Die oeffentliche Anwendung, die Ergebnisdaten und die Exporte koennen ohne erneuten Modellaufruf erhalten und geprueft werden. Page-JSON bewahrt den internen Arbeitsstand; METS/MODS und PAGE XML bilden den institutionellen Austauschpfad. Die Exportstufen sind deterministisch und von der Transkriptions-API getrennt.

Eine vollstaendige Neuberechnung der Transkription und der VLM-basierten Layoutanalyse bleibt an proprietaere Modelle, ihre Verfuegbarkeit und ihr Laufzeitverhalten gebunden. Selbst bei gleicher Modellkennung ist ein identischer Output nicht garantiert. Der Reproduzierbarkeitsanspruch gilt fuer die aufgezeichneten Ergebnisse und die deterministischen Transformationen. Modellinferenz bleibt unter Anbieter- und Modellwechsel veraenderlich. Das Projekt erzeugt damit dauerhafte statische Ergebnisse mit einer gemieteten Faehigkeit. Die Abschaltung des Transkriptionsmodells im Mai 2026 hat die Ergebnisse nicht beruehrt, einen Neulauf aber bis zur Wahl eines anderen Modells unmoeglich gemacht. Die technische Auspraegung dieser Grenze steht in [[architecture]].

## Quellenhierarchie

Der aktuelle Code und die Ergebnisdaten belegen das implementierte Verhalten. Die spezialisierten Dokumente unter `knowledge/` erklaeren Verfahren und Entscheidungen. Spaetere Projektentscheidungen werden in [[specification]] und [[journal]] fortgeschrieben.

## Literatur

- Vogeler, G. (2022). Edition – Protoedition – Reproduktion: Der digitale Wandel. *Geschichte in Wissenschaft und Unterricht* 73(9/10), 498–511.
- Vogeler, G. (2025). Die Konzentrische Edition. In: U. Rasche et al. (Hg.), *Der kaiserliche Reichshofrat*. Köln: Böhlau. DOI: 10.7788/9783412530563.489
