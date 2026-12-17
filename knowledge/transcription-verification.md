---
title: "Verifikationskonzept"
aliases: [verification-concept, evaluation-results, "Verifikationskonzept", "CER-Baseline"]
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
created: 2026-04-01
updated: 2026-12-17
authors: [Christopher Pollin]
type: concept
related:
  - "[[transcription-guidelines]]"
  - "[[data]]"
  - "[[layout-analysis-architecture]]"
  - "[[editorial-methodology]]"
---

# Verifikationskonzept: Qualitaetsmessung der SZD-HTR-Pipeline

Wie misst und sichert das Projekt die Qualitaet von VLM-Transkriptionen ohne vorab existierende Ground Truth? Das Dokument buendelt die Bausteine: Ground-Truth-Strategie (§1), automatische Qualitaetssignale (§2), Prompt-Wirksamkeit (§3), Cross-Model-Verification (§4), Verification-by-Vision (§5), Viewer-Integration (§6), Modellkonsensus mit Judge (§7) und Agent-Verifikation (§8) — plus den Forschungsstand, der diese Entscheidungen begruendet.

---

## Review-Modell: drei Status (Operator-Entscheidung 2026-06-10)

Das frueher hier beschriebene 4-Tier-Modell (GT ✓ / Geprueft / Agent ✓ / Review noetig) ist zu einem Drei-Status-Modell zusammengefasst:

| Status (Anzeige) | `review.status` im JSON | Bedeutung |
|---|---|---|
| **Mensch-geprueft** | `gt_verified` oder `approved` | Ein Mensch hat jede Seite am Faksimile gegengelesen und bei Bedarf korrigiert. Gilt im Projekt als verifiziert UND als Ground Truth fuer die CER-Berechnung. Approve heisst verbindlich: gegengelesen, nicht ueberflogen. |
| **Agent-geprueft** | `agent_verified` | Claude-Vision-Agent hat Bild und Transkript verglichen (§8). Kann stimmen, ersetzt keine menschliche Pruefung. |
| **Ungeprueft** | kein `review`-Block | Nur Pipeline-Selbsteinschaetzung. |

Wesentliche Punkte:

- **`needs_review` ist kein Status mehr**, sondern ein Triage-Hinweis ("zuerst sichten") innerhalb von Ungeprueft, gespeist aus den Qualitaetssignalen (§2).
- Die gespeicherten `review.status`-Werte sind **unveraendert** (`gt_verified`, `approved`, `agent_verified` existieren weiter); die Zusammenfassung passiert in der Anzeige-Schicht (`docs/app.js`, `isHumanChecked()`/`isAgentChecked()`).
- Beim Editieren bleibt das LLM-Original je Seite in `edit_history` erhalten (`serve.py`, §8.6).

Der Korpus umfasst inzwischen fuenf Sammlungen; neu ist `autographen` (SZ-AAL, 379 Objekte, davon 377 transkribiert; reine Briefkonvolute → Prompt-Gruppe I; Anzeige-Label "Briefkonvolute (SZ-AAL)").

---

### Nachgezogener Export zu o_szd.2215

Das Page-JSON und beide TEI-Fassungen geben die in der gespeicherten Transkription korrigierte Lesung „Uhu“ auf Scan 1 wieder. Der Export übernimmt den historischen Objektstatus `approved`. Er dokumentiert in diesem Fall die Prüfung des gedruckten Textes. Die reproduzierte Manuskriptstelle enthält weiterhin unsichere und durch die Abbildung verdeckte Partien. Die angereicherte TEI weist solche Stellen mit `<unclear>` und `<gap>` aus. Beide TEI-Kopfzeilen kennzeichnen ihn als überlieferten Status und weisen den Geltungsbereich in einer Anmerkung aus. Für eine Referenz auf Zeichenebene zählt die tatsächlich geprüfte Textregion.

Der Nachlauf vom 29. November 2026 verwendet die [versionierte Transkription](../results/aufsatzablage/o_szd.2215_gemini-3.1-flash-lite-preview.json) (SHA-256 `93d60618e3096ff1395cc92813864f894b1d70e5b9c4b577d2864eda727be5b9`). Das [Page-JSON](../results/aufsatzablage/o_szd.2215_page.json) besteht die Prüfung gegen Page-JSON 0.2. Die [Basis-TEI](../results/aufsatzablage/o_szd.2215.tei.xml) und die [angereicherte TEI](../results/aufsatzablage/o_szd.2215.enriched.tei.xml) bestehen TEI All 4.11. Die bereits veröffentlichten Seitennotizen bleiben im Page-JSON erhalten. Neuere interne Arbeitsnotizen verbleiben im Quellstand.

Die beiden Exporter wenden diese Regeln auch bei erneuten Läufen an. Die [Objektmetadaten](https://github.com/chpollin/szd-htr-ocr-pipeline/blob/main/pipeline/export_metadata.py) geben für o_szd.2215 die bereits veröffentlichten Seitennotizen vor. Sobald weitere Notizen zur Veröffentlichung freigegeben sind, werden sie dort der jeweiligen Seitenzahl zugeordnet. Ein SHA-256-Fingerabdruck der Seitenzahlen und Transkriptionen in ihrer gespeicherten Reihenfolge bindet die Angabe zum historischen Geltungsbereich an diese Fassung. Bei abweichendem Text weist die TEI darauf hin, dass für die vorliegende Fassung kein Geltungsbereich der gespeicherten Freigabe belegt ist. Für die Rechteangabe verwendet der Page-JSON-Export die Metadaten aus dem lokalen Backup. Der [Regressionstest](https://github.com/chpollin/szd-htr-ocr-pipeline/blob/main/tests/test_export_2215.py) führt die Exporte für o_szd.2215 und ein Kontrollobjekt je zweimal in einem temporären Verzeichnis aus. Beide TEI-Fassungen von o_szd.2215 stimmen mit den versionierten Fassungen überein. Im Page-JSON hängt allein der Exportzeitstempel vom jeweiligen Lauf ab.

## Ausgangslage (historisch, April 2026)

Die VLM-Selbsteinschaetzung erwies sich frueh als wertlos: Bei den ersten 16 Objekten meldete das Modell fast durchgehend "high confidence" — fuer saubere Typoskripte ebenso wie fuer fuenfseitige Kurrent-Handschriften (o_szd.72, Tagebuch 1918). In ca. 57.000 transkribierten Zeichen fanden sich genau ein `[...]`- und ein `[?]`-Marker, obwohl die Prompts explizit Unsicherheitsmarker bei Kurrent-Ambiguitaeten verlangen. Die Vorsichts-Guidance wird ignoriert; strukturelle Guidance (Briefformat) wird befolgt.

Daraus ergaben sich drei Probleme:
1. Keine Ground Truth, um die tatsaechliche Fehlerrate zu messen.
2. Kein funktionierender Mechanismus, um problematische Transkriptionen fuer menschliche Pruefung zu markieren.
3. Unbekannt, ob die Gruppen-Prompts die Qualitaet tatsaechlich verbessern.

Die quality_signals wurden iterativ kalibriert: v1.0 flaggte 63% der Objekte (Session 8, unbrauchbar fuer Triage), v1.4 ~41%, v1.5 ~25–27% (Stand 2026-04-03, 330/1328 Objekte). Parallel entstanden Modellkonsensus-Validierung (§4.7), GT-Pipeline (§7.1) und Agent-Verifikation (§8), die das manuelle GT-Sample (§1) weitgehend ersetzt haben.

---

## 1. Ground Truth

### 1.1 Zweck

Ein verifiziertes Referenz-Sample dient zwei Zwecken:
- **Fehlertypologie**: Welche Fehler macht die Pipeline? (Zeichenverwechslungen, Auslassungen, Halluzinationen, Strukturfehler)
- **Metrische Basislinie**: Wie hoch ist die Fehlerrate, aufgeschluesselt nach Gruppe, Sprache und Schwierigkeitsgrad?

Ohne Basislinie sind Optimierungen (Prompt-Tuning, Bildgroesse) nicht messbar. **Heute gilt:** Als Ground Truth zaehlen menschlich gepruefte Texte (Status Mensch-geprueft); die CER-Baseline steht in `reports/cer-baseline-report-2026-04-02.md`. Gemessen wird damit die Korrekturrate an der vorgelegten Modellfassung. Wie weit sie reicht, steht unter „Reichweite der menschlichen Prüfungen“.

### 1.2 Sample-Design (historische Planung)

Das urspruenglich geplante manuelle 30-Objekt-Sample (~100–150 Textseiten, alle 9 Prompt-Gruppen mit je 2–3 Objekten, Schwierigkeitsspektrum leicht/mittel/schwer, Sprachen DE/FR/EN) wurde nicht als eigener Arbeitsgang ausgefuehrt. Begruendung der Dimensionierung (bleibt gueltig): CER/WER haengen von der Zeichenmenge ab, nicht von der Objektzahl; der Engpass ist die manuelle Referenztranskription (15–45 Min/Seite). Ersetzt wurde das Design durch Modellkonsensus-Validierung (§4.7) plus 3-Modell-GT-Pipeline (§7.1) plus Expert-Review im Viewer — manuelle Arbeit konzentriert sich seither auf Divergenz-Faelle statt auf Volltranskription.

### 1.3 Fehlertypen

Diplomatische Transkription produziert eine eigene Fehlertaxonomie:

| Fehlertyp | Beschreibung | Beispiel | Schwere |
|---|---|---|---|
| **Zeichenfehler** | Falsches Zeichen an richtiger Position | "n" statt "u", "f" statt "s" (Kurrent) | niedrig (einzeln), hoch (systematisch) |
| **Wortfehler** | Ganzes Wort falsch gelesen | "Eltern" statt "Altern" | mittel |
| **Auslassung** | Text im Faksimile, fehlt in Transkription | Ganze Zeile uebersprungen | hoch |
| **Halluzination** | Text in Transkription, nicht im Faksimile | Erfundene Woerter oder Saetze | sehr hoch |
| **Strukturfehler** | Reihenfolge, Seitenumbruch, Spalten falsch | Spalte 2 vor Spalte 1 | mittel |
| **Markup-Fehler** | Unsicherheitsmarker fehlen oder falsch | Unleserliches Wort ohne [...] | mittel |
| **Duplikat** | Derselbe Text doppelt transkribiert | Seite 1 und 3 identisch | hoch |
| **Anachronismus** | Zeichen aus falscher historischer Periode (Levchenko 2025) | Langes s (ſ) in Zweig-Text | mittel-hoch |

Halluzination, Duplikat und Anachronismus verdienen besondere Aufmerksamkeit: Sie sind bei VLMs bekannte Phaenomene und mit reinen Zeichenmetriken (CER) schlecht erfassbar, weil sie den Text verlaengern statt veraendern.

### 1.4 Evaluationsmetriken

**Primaermetrik CER** = (S + D + I) / N (Substitutionen, Loeschungen, Einfuegungen relativ zur Referenz; Levenshtein auf Zeichenebene). Standardmetrik der HTR-Forschung; <5% gilt als gut, <2% als sehr gut. **Sekundaermetrik WER**: dieselbe Formel auf Wortebene — intuitiver, aber tokenisierungsempfindlich.

Zusatzmetriken fuer diplomatische Transkription: Auslassungsrate (D/N), Halluzinationsrate (I/M), Markup-Praezision und -Recall (nur auswertbar, wenn die Referenz ebenfalls [?]/[...]-Stellen markiert — Teil der Annotationsrichtlinie).

### 1.5 Normalisierung vor der CER-Berechnung

Pipeline-Output und Referenz muessen auf derselben Repraesentationsebene verglichen werden (implementiert in `evaluate.py`):

1. Unicode-Normalisierung (NFC)
2. Whitespace-Normalisierung (Mehrfach-Leerzeichen → eins, Trailing-Whitespace weg)
3. Zeilenumbrueche: `\r\n` → `\n`
4. **Keine** Gross/Kleinschreibungs-Normalisierung (bedeutungstragend)
5. **Keine** Interpunktions-Entfernung (gehoert zur diplomatischen Transkription)

Markup (`[?]`, `[...]`, `~~...~~`, `{...}`) wird fuer die Basis-CER entfernt, fuer Markup-Metriken separat ausgewertet.

Einen Entwurf für ein versioniertes Normalisierungsprofil und für die Aggregation der CER enthält der Abschnitt [Normalisierungsprofil und Aggregation der CER (Entwurf)](#normalisierungsprofil-und-aggregation-der-cer-entwurf) am Ende dieses Dokuments.

### 1.6 CER-Schwellen pro Gruppe

| CER-Bereich | Bewertung | Handlung |
|---|---|---|
| **< 5%** | Sehr gut, Pipeline funktioniert | Batch fortsetzen, quality_signals als Triage |
| **5–15%** | Brauchbar mit Review | Batch fortsetzen, Cross-Model-Verification einplanen |
| **15–30%** | Problematisch | Prompt-Ueberarbeitung, Batch nur mit manuellem Review |
| **> 30%** | Unbrauchbar | Anderes Modell, Preprocessing oder Gruppe ausschliessen |

**Empirische Validierung (Session 18–20):** An 62 verifizierten Objekten (18 human-approved, 44 agent-verified) liegen alle 9 Gruppen im Bereich <5% (gedruckter Text) bis ~10% (schwierige Handschrift/Tabellen). Details → `reports/cer-baseline-report-2026-04-02.md`.

---

## Stand der Forschung (April 2026)

### Quellen

| Kuerzel | Referenz | Zugang |
|---|---|---|
| LEV25 | Levchenko (2025): "Evaluating LLMs for Historical Document OCR." arXiv:2510.06743 | Volltext gelesen |
| HUM24 | Humphries et al. (2024): "Unlocking the Archives." arXiv:2411.03340 | Volltext gelesen |
| GUT25 | Gutteridge et al. (2025): "Judge a Book by Its Cover." arXiv:2502.20295 | Volltext gelesen |
| CRO25 | Crosilla, Klic, Colavizza (2025): "Benchmarking LLMs for HTR." J. of Documentation 81(7). arXiv:2503.15195 | Volltext gelesen |
| DIE25 | Diez Garcia et al. (2025): "Evaluating VLMs for HTR." DisTech 2025, Springer | Nur Abstract/Fazit |
| STR22 | Stroebel et al. (2022): "Evaluation of HTR models without Ground Truth Material." LREC 2022 | Abstract/Metriken |
| ZHA25 | Zhang et al. (2025): "Consensus Entropy." arXiv:2504.11101, ICLR 2026 | Abstract/Methode |
| RCO26 | "From Plausibility to Verifiability: Risk-Controlled Generative OCR." arXiv:2603.19790 | Abstract |
| BEY26 | Beyene & Dancy (2026): "A Survey of OCR Evaluation Methods … and the Invisibility of Historical Documents." arXiv:2603.25761 | Abstract/Methodik |
| OCR25 | "OCR-Quality: A Human-Annotated Dataset." arXiv:2510.21774 | Abstract |

### Befund 1: CER-Erwartungswerte

| Quelle | Dokumenttyp | Sprache | Bestes Modell | CER |
|---|---|---|---|---|
| CRO25 | Modern handschriftlich (IAM) | EN | GPT-4o-mini | 1.7% |
| CRO25 | Modern handschriftlich (RIMES) | FR | Claude 3.5 Sonnet | 1.6% |
| LEV25 | 18. Jh. Druck, Zivilschrift | RU | Gemini-2.5-Pro | 3.4% |
| HUM24 | 18./19. Jh. handschriftlich | EN | Claude Sonnet-3.5 | 5.7–7.3% |
| CRO25 | 18. Jh. handschriftlich (LAM) | IT | Claude 3.5 Sonnet | 20.6% |
| CRO25 | 15.–19. Jh. handschriftlich (READ2016) | DE | Claude 3.5 Sonnet | 71.2% |
| CRO25 | 19. Jh. mehrsprachig (ICDAR2017) | DE/FR/IT | Claude 3.5 Sonnet | 41.2% |

**Implikation:** Fuer Typoskripte (B) und Druck (F, H) sind <5% realistisch. Zweigs Handschrift (Mischung aus Latein- und Kurrentelementen, fruehes 20. Jh.) liegt zwischen "modern handschriftlich" und den katastrophalen READ2016-Werten fuer historisches Deutsch. CER daher immer getrennt nach Gruppe und Sprache reporten — ein Aggregatwert ueber den Gesamtbestand waere bedeutungslos.

### Befund 2: Selbstkorrektur funktioniert nicht — Kreuzkorrektur schon

- **HUM24:** Claude korrigiert Transkribus-Output (anderes System, mit Bild): CER 8.0% → 1.8% (−78%).
- **CRO25:** Selbstkorrektur (Modell korrigiert sich selbst) verschlechtert meist drastisch: Claude 3.5 auf IAM 1.75% → 8.55%, auf Bentham 10.97% → 40.87%. Open-Source-Modelle durchgehend schlechter.
- **LEV25:** Korrektur ohne Bild verschlechtert konsistent; mit Bild "re-performen" Modelle OCR statt zu korrigieren.

**Aufloesung:** Kreuzkorrektur (Modell A korrigiert Modell B, mit Quellbild) kann funktionieren; Selbstkorrektur nicht — LLMs generieren neu statt minimal zu editieren. Konsequenz: Ein Korrektur-Durchlauf braucht ein anderes Modell UND das Quellbild. Selbstkorrektur mit demselben Gemini-Modell ist ausdruecklich nicht empfohlen.

### Befund 3: Over-Historicization

LEV25 identifiziert einen Halluzinationstyp: VLMs fuegen archaische Zeichen aus der falschen Periode ein (GPT-4o inseriert in 59% der Dateien kirchenslawische Zeichen in 18.-Jh.-Texte). Metriken: HCPR (Historical Character Preservation Rate) und AIR (Archaic Insertion Rate), im Paper nur deskriptiv definiert. Fuer SZD relevant als Fehlertyp "Anachronismus" (§1.3): Gemini koennte bei Zweig langes s (ſ) oder archaische Ligaturen einfuegen. Bei den ersten 16 Objekten nicht beobachtet; Risikogruppe sind Fraktur-Texte und historische Handschrift.

### Befund 4: Kontext verbessert Multi-Page-Transkription

GUT25: OCR-Output des Gesamtdokuments plus nur das Bild der ersten Seite verbessert Folgeseiten erheblich (gpt-4o-mini: CER 0.037 → 0.017). Der Effekt kommt von dokumentspezifischem Kontext (Schriftbild, Layout, Fehlerpatterns), nicht von Domaenenwissen. Bemerkenswert: gpt-4o-mini uebertrifft gpt-4o haeufig — "leistungsfaehiger" heisst nicht "besser fuer HTR" (staerkere Modelle aendern zu viel).

### Befund 5: GT-freie Qualitaetsschaetzung ist moeglich

STR22: Proxy-Metriken ohne Ground Truth — Dictionary Word Ratio, Token Ratio, Pseudo-Perplexity (MLM-basiert) — korrelieren mit CER. PPPL ist sprachunabhaengig, erfordert aber eine zusaetzliche Modell-Abhaengigkeit. (Exakte Korrelationswerte nicht verifizierbar, PDF-Zugang fehlgeschlagen.) Im Projekt blieb PPPL eine nicht gezogene Eskalationsstufe; die DWR wurde implementiert und empirisch verworfen (§2).

### Befund 6: Proprietaere VLMs vs. spezialisierte HTR-Systeme

CRO25 und DIE25: Auf modernen Handschriften schlagen VLMs Transkribus (1.7% vs. 9.1% CER auf IAM); auf historischem Deutsch liegt Transkribus deutlich vorn. Falls kuenftig andere Modelle getestet werden, gehoert Transkribus als Baseline dazu.

### Befund 7: Multi-VLM-Konsensus als GT-freier Qualitaetsproxy

- **ZHA25 (ICLR 2026):** Consensus Entropy — korrekte Transkriptionen konvergieren im Output-Space, Fehler divergieren. 15.2% hoehere F1 als VLM-as-Judge, Eskalation nur bei 7.3% der Inputs noetig; training-free.
- **RCO26:** Accept/Abstain-Framework — Cross-View-Stabilitaet als auditierbarer Deployment-Vertrag.
- **BEY26:** Unsupervised Evaluation fuer historische Digitalisate (Semantic Coherence, Region Entropy Divergence, Textual Redundancy).

**Implikation (Stand 2026-10-28):** Die Literatur stuetzt Multi-VLM-Konsensus als Triage-Signal, das Divergenz-Faelle in den manuellen Review lenkt. Hohes Agreement zeigt, dass die Modelle konsistent lesen. Ob sie richtig lesen, zeigt es nicht, weil Modelle denselben Fehler teilen koennen (§2.4, §4.2). Das Projekt fuehrt Modellkonsensus deshalb als selektives Diagnosewerkzeug. Er setzt keine Vertrauensstufe, und das Statistik-Dashboard zeigt ihn seit Session 23 (2026-04-03) nicht mehr ([[journal]]). Die GT-Pipeline (§7.1) liefert Entwuerfe fuer die menschliche Pruefung, keine Ground Truth.

Fruehere Fassung (April 2026). Hier stand, dass eine Transkription bei hohem Agreement als automatisch generiertes GT akzeptiert werden koenne (Ensemble Agreement Error Rate ~2–6 % laut LLM-Generated-GT-Literatur) und dass diese Behauptung am eigenen Korpus validiert sei. Eine solche Validierung gegen menschlich gepruefte Texte hat nicht stattgefunden. §7.1 misst die Uebereinstimmung der drei Modelle untereinander, und das Expert-Review der GT-Entwuerfe ist unvollstaendig ([[plan]], Phase 4a).

### 7.1 Empirische Umsetzung: GT-Pipeline (Session 14)

Implementiert in `pipeline/generate_gt.py`:
- Modell A: Gemini 3.1 Flash Lite (existierende Transkription)
- Modell B: Gemini 3 Flash (aus Modellkonsensus-Verifikation, `verify.py`)
- Modell C: Gemini 3.1 Pro (staerkstes Modell)
- Expert: Mensch im Frontend (GT-Review-Modus mit 3-Varianten-Ansicht, Approve-Workflow)

Merge-Logik pro Seite: alle 3 paarweise CER < 2% → `consensus_3of3`; bestes Paar CER < 5% → `majority_2of3` (staerkeres Modell gewaehlt); sonst `pro_only` (Pro-Version als Draft).

**Ergebnis (18 GT-Objekte, 46 Content-Seiten):**

| Merge-Typ | Seiten | Anteil |
|---|---|---|
| consensus_3of3 | 15 | 33% |
| majority_2of3 | 20 | 43% |
| pro_only | 11 | 24% |

76% der Content-Seiten haben mindestens 2/3-Uebereinstimmung; der Expert-Review konzentriert sich auf die pro_only-Seiten. Kosten gesamt inkl. Flash-Konsensus: ca. $8–12.

---

## 2. Konfidenz-Ersatz: quality_signals

### 2.1 Problem

Das `confidence`-Feld ("high"/"medium"/"low") ist eine VLM-Selbsteinschaetzung aus demselben API-Call wie die Transkription — empirisch ohne Informationsgehalt (fast alles "high"). Auch die Inline-Marker taugen nicht: Gemini setzt fast nie `[?]`/`[...]`, sondern **erfindet Woerter statt Marker zu setzen** (Nonsens-Halluzination). Niedrige Marker-Dichte heisst nicht "gut", sondern "uninformativ".

Ersatz: automatisch berechenbare Textstatistik-Signale, nach der Transkription ohne weiteren API-Call berechnet (`quality_signals.py`). Sie messen keine Korrektheit, sondern priorisieren menschlichen Review-Aufwand (Triage "zuerst sichten" innerhalb des Status Ungeprueft).

### 2.2 Signalkatalog (v1.7, Stand des Codes)

`quality_signals.py` klassifiziert zunaechst jede Seite (`page.type`: `content`/`blank`/`color_chart`, aus Notes + Textlaenge) und ergaenzt fehlende Seiten (`_fill_missing_pages()`: VLM-Seitenzaehlung wird auf die Bildanzahl synchronisiert, Luecken als Leerseiten aufgefuellt — behebt die Seiten-Bild-Desynchronisation, 41 Objekte backfilled). Ausgenommen sind Platzhalter fuer Scans, die ans Modell gingen, aber ohne Transkription zurueckkamen (Notes beginnen mit `Chunk-Fehler` oder `Nicht transkribiert`): Sie sind ungelesen, nicht leer, und gelten seit v1.7 als `content`. Signale rechnen nur auf Content-Seiten, wo sinnvoll.

| Signal | Berechnung (v1.7) | Rolle | Empirische Precision* |
|---|---|---|---|
| `transcription_status` | `failed`: `result` hat nur `raw` (Antwort nicht auswertbar, kein Text); `partial`: mindestens ein Platzhalter-Scan (`untranscribed_pages`); sonst `complete` | → needs_review (`transcription_failed` / `transcription_partial`) | kein Schaetzwert, sondern ein Befund — jeder Treffer braucht einen Neulauf |
| `page_length_anomaly` | Content-Seite mit 0 < Zeichen < 10% des Medians; Umschlag-/Adressseiten ausgenommen (Notes-Erkennung, v1.6) | → needs_review | 100% (2/2) auf Session-21-Set; im Brief-Set SZ-AAL waren 7/28 Flags Umschlag-False-Positives (Agent-Triage 2026-06-10) |
| `page_image_mismatch` | `n_pages != n_images` ODER >75% der Content-Seiten leer | → needs_review | 100% (3/3) |
| `language_mismatch` | Stoppwort-Heuristik (Top-20 DE/FR/EN) vs. TEI-Sprache; nur bei ≥50 Woertern und klarer Erkennung | → needs_review | 50% (4/8) — misst eher Metadaten-Inkonsistenz |
| `duplicate_page_pairs` | Jaccard > 0.9 auf Wortmengen, beide Content-Seiten > 50 Zeichen | nur informativ | 0% (0/1) — flaggt Korrekturfahnen (zwei Fassungen derselben Fahne) und Register; zudem False-Positives bei Color-Chart-Doppelfotografie |
| `marker_density` | ([?] + [...]) / Woerter | nur informativ | wertlos — Gemini setzt fast keine Marker |
| DWR (`dwr_score`) | Anteil Woerter in Frequenzliste (~500 Woerter DE/FR/EN) | **entfernt in v1.5** | Spearman rho=0.05, Precision 40%, Recall 13%, F1=0.20 — misst Prosadichte, nicht Qualitaet (Eigennamen, Fremdsprachen, Tabellen verzerren) |
| `group_text_density` | Z-Score der Textdichte innerhalb der Gruppe | **nie implementiert** | — |

\* Evaluation gegen 62 agent-verifizierte Objekte (Session 21).

`needs_review` ist die Disjunktion der vier aktiven Kriterien; `needs_review_reasons` listet die Ausloeser. Alle Felder (inkl. Zaehlwerte, `page_types`, `chars_per_page`, Sprachfelder) stehen im Ergebnis-JSON unter `quality_signals` — massgeblich ist der Code, nicht eine Schema-Kopie hier.

### 2.3 Kalibrierungsgeschichte

| Version | Aenderung | needs_review-Rate |
|---|---|---|
| v1.0 (Session 8) | Erstfassung, 6 Signale | 63% (10/16) — unbrauchbar; Hauptursache: `page_image_mismatch` feuerte bei jedem Objekt mit Leerseiten (im SZD-Nachlass der Normalfall) |
| v1.2 | Leerseiten-Klassifikation (`page.type`), DWR integriert | — |
| v1.4 (Session 14) | Duplikat-Mindestlaenge 200 → 50 Zeichen (erkennt Seiten-Halluzination) | ~41% |
| v1.5 (Session 22) | DWR entfernt, `marker_density` und `duplicate_pages` aus needs_review entfernt, Anomalie-Schwelle 20% → 10% des Medians, Sprachsignal-Guards | ~25–27% (330/1328) |
| v1.6 (Session 26) | Umschlag-/Adressseiten von `page_length_anomaly` ausgenommen (legitim kurz; in Briefbestaenden Haupt-False-Positive: kurze Adressseite gegen Median langer Briefseiten) | 43 Flags weniger ueber alle Sammlungen, kein neues |
| v1.7 (2026-09-25) | `transcription_status`: Totalausfaelle und ungelesene Scans als eigene Kategorie; Platzhalter-Scans nicht mehr als Leerseite klassifiziert. Nur die 67 betroffenen Objekte neu berechnet (`backfill_quality_signals.py --incomplete-only`), alle anderen bleiben v1.6 | 16 failed, 51 partial (1.675 ungelesene Scans) |

Lehre: Schwellenwerte ohne empirische Kalibrierung sind zu aggressiv; jedes Signal muss gegen verifizierte Objekte auf Precision geprueft werden, bevor es Review-Aufwand erzeugen darf.

### 2.4 GT-freie Qualitaetsschaetzung: Grenzen

Alle GT-freien Ansaetze (heuristische Signale, Pseudo-Perplexity, Cross-Model-Agreement) messen *Plausibilitaet* oder *Konsistenz*, nicht *Korrektheit*. Ein fluessig lesbarer Text kann trotzdem falsch gelesen sein; plausible Halluzinationen erkennt keiner dieser Ansaetze zuverlaessig. Sie ergaenzen die Ground-Truth-Evaluation, ersetzen sie nicht. Pseudo-Perplexity (STR22) bleibt eine moegliche Eskalationsstufe, falls die einfachen Signale nicht ausreichen — bisher nicht noetig.

---

## 3. Prompt-Wirksamkeit (offenes Experiment)

Das geschichtete Prompt-System (System → Gruppe bzw. Objekt-Override → Objekt-Kontext aus TEI) ist die zentrale Designentscheidung der Pipeline. Ungeklaert ist, ob die Gruppen-Prompts (9 Dateien) messbar besser sind als ein generischer System-Prompt — oder totes Gewicht. Plausibel ist beides: Kurrent-Verwechslungshinweise koennten gezielt Fehler reduzieren; moderne VLMs koennten sie aber auch redundant machen (Overpriming-Risiko). Empirisch steht fest (Session 8): Vorsichts-Guidance (Marker setzen) wird ignoriert, strukturelle Guidance (Briefformat) wird befolgt.

**Versuchsaufbau (geplant, nicht ausgefuehrt):** Gepaarter Vergleich — jedes GT-Objekt dreimal transkribieren (V1 nur System-Prompt, V2 + Gruppen-Prompt, V3 + Objekt-Kontext), CER-Differenzen pro Objekt und Gruppe auswerten. Der gepaarte Vergleich eliminiert die Objektvarianz. Kosten: ~90 API-Calls (<3 USD). Setzt verlaessliche Referenztexte voraus — mit dem wachsenden Bestand an Mensch-geprueften Objekten inzwischen gegeben. Konsequenzen je nach Befund: Gruppen-Prompts behalten, vereinfachen oder streichen; TEI-Kontext kann auch schaden (Halluzinationen durch zu viel Kontext).

---

## 4. Cross-Model-Verification

### 4.1 Ansaetze

Kann ein zweites VLM Qualitaet verbessern oder problematische Stellen finden — ohne manuelles GT? Die Literatur (Befund 2) sagt: Kreuzkorrektur mit Bild ja, Selbstkorrektur nein.

- **Ansatz A — unabhaengige Doppeltranskription (Agreement):** Beide Modelle transkribieren unabhaengig; Uebereinstimmung = hohes Vertrauen, Abweichung = lokalisierter Pruefbedarf. Parallelisierbar, methodisch sauber, liefert automatisch einen Diff. Risiko: gemeinsamer systematischer Bias bleibt unentdeckt.
- **Ansatz B — heterogene Korrektur (Humphries):** Modell B erhaelt Bild + Transkription von A und korrigiert. Direkter, aber sequentiell, und mit Levchenkos "Re-Generation statt Korrektur"-Risiko.

**Gewaehlte Strategie: Agreement-First** (Ansatz A auf breiter Front, implementiert als Modellkonsensus in `verify.py`); Ansatz B allenfalls selektiv fuer auffaellige Objekte, und nur wenn GT-Daten zeigen, dass er die CER tatsaechlich verbessert.

Historische Anmerkung: Urspruenglich war Claude Sonnet als Zweitmodell empfohlen (maximale Anbieter-Diversitaet). Implementiert wurde Gemini 3 Flash (`VERIFY_MODEL` in `verify.py`) — guenstiger, derselbe Anbieter; die Diversitaet kommt stattdessen durch den Claude-Judge (§7) und die Agent-Verifikation (§8) herein.

### 4.2 Agreement-Interpretation

Agreement wird als CER zwischen den Modellen (nicht gegen GT) gemessen: <3% hohe Uebereinstimmung, 3–10% moderate Abweichung (Review empfohlen), >10% starke Abweichung (manuelle Pruefung). **Agreement ist notwendig, nicht hinreichend:** Zwei Modelle koennen sich auf denselben Fehler einigen, besonders bei systematischen Kurrent-Biases.

### 4.3 Empirische Ergebnisse: Modellkonsensus-Validierung (Session 14)

27 Objekte, stratifiziert (3 pro Gruppe), via `verify.py --sample 3 --force`. Modell A: Gemini 3.1 Flash Lite, Modell B: Gemini 3 Flash. Metriken: `effective_cer` (Minimum aus ordered/orderless CER) + `word_overlap` (Jaccard auf Wortmengen, order-invariant).

**4-Tier-Klassifikation (so im Code, `verify.py`):**

| Kategorie | Kriterium | Anzahl | Anteil |
|---|---|---|---|
| consensus_verified | effective_cer < 3% ODER (word_overlap ≥ 95% UND cer < 10%) | 7 | 26% |
| consensus_moderate | effective_cer < 10% ODER word_overlap ≥ 90% | 9 | 33% |
| consensus_review | word_overlap ≥ 75% | 4 | 15% |
| consensus_divergent | Rest | 7 | 26% |

**Nach Gruppe:** Korrekturfahne 3/3 verified (<1% CER — gedruckter Text ist geloest); Typoskript und Zeitungsausschnitt solide; Handschrift variabel (2 verified, 1 divergent); Kurztext instabil (wenig Text = instabile Metrik); Korrespondenz 3/3 divergent — die echte Herausforderung.

**Kernerkenntnisse:**
1. **Reading-Order-Divergenz** ist die Hauptursache hoher CER bei komplexen Layouts: o_szd.142 hat CER 55%, aber word_overlap 100% — identische Woerter in anderer Reihenfolge (Marginalia, Spalten). `word_overlap` loest dieses Messproblem.
2. **Seiten-Halluzination:** Flash Lite dupliziert gelegentlich kurze Seiten (o_szd.101); seit v1.4 erkennbar.
3. **Bleed-Through:** VLM transkribiert durchscheinenden Rueckseitentext; System-Prompt Regel 9 adressiert das.
4. **VLM-Nondeterminismus:** Dasselbe Objekt liefert je Lauf unterschiedliche CER (o_szd.101: 10% vs. 55%). Temperature 0.1 ist nicht deterministisch genug.

---

## 5. Verification-by-Vision (VbV)

VLMs vergleichen Faksimile-Bild mit Transkriptionstext und identifizieren Fehler — staerker als reiner Text-Text-Vergleich (§4), weil das Quellbild einbezogen wird. Zwei Kanaele: Claude Code Agent (Read-Tool mit Vision, $0, ~2–5 Min/Objekt) und Gemini API (Bild + Text, ~$0.001/Seite). Merge: beide finden Fehler X = hoch konfident; nur einer = mittel; keiner = verified.

**Error-Markup:** `«original→korrektur|konfidenz»`, z.B. `«entbalten→enthalten|0.8»` (Guillemets kollidieren mit keinem bestehenden Markup).

**Empirische Befunde (Session 11, 8 Objekte):**

| Muster | Befund |
|---|---|
| Gedruckter Text (Antiqua) | Durchgehend korrekt, 0 Fehler |
| Fraktur | >99% korrekt, typische Verwechslungen (fl-Ligatur, langes s, u/n) |
| Handschrift | Einzelwort-Ambiguitaeten, keine Halluzinationen; d/r-Verwechslung bei Korrespondenz |
| Handschriftliche Korrekturen | Schwaechste Schicht (~60–70%), Nonsens-Woerter bei Ueberlagerungen |
| Pipeline-Bug | Objekte mit >60 Bildern erzeugten leere Ergebnisse (o_szd.147) |

Methodische Grenze: Claude und Gemini teilen VLM-typische Kurrent-Schwaechen — Cross-Model-Agreement ist dort weniger informativ. VbV wurde in Session 18 als Agent-Verifikation (§8) operationalisiert und persistiert.

---

## 6. Viewer-Integration (implementiert)

Die urspruenglichen Frontend-Anforderungen sind umgesetzt und vom Drei-Status-Modell ueberformt:

- **Katalog:** Spalte "Status" (vormals "Review") zeigt Mensch-geprueft / Agent-geprueft / Ungeprueft; ⚠ markiert "zuerst sichten" (Triage). Eine eigene Qualitaets-/Signale-Spalte gibt es nicht mehr; Filter nach Review-Status inkl. "zuerst sichten".
- **Objektansicht:** Qualitaetssignale (Marker, Duplikate, Sprachkonsistenz, Leerseiten), Modellkonsensus-Tab und Korrektur-Diff (`edit_history`) erscheinen nur hier.
- **Editorial Progress und Stats-Donut:** drei Status — Gruen = Mensch, Blau = Agent, Grau = Ungeprueft; Amber nur als Triage-Akzent.
- **Diff/Edit:** Side-by-Side-Vergleich zweier Transkriptionen bzw. Original vs. Korrektur; Edit-Workflow via `serve.py`-API (POST `/api/approve`, `/api/edit`).
- **GT-Review-Modus:** 3-Varianten-Ansicht der GT-Drafts mit Source-Badges und Approve (setzt `gt_verified`).
- **CER-Anzeige:** pro Objekt, wo Referenz (Mensch-geprueft) vorliegt; Farbkodierung gruen <5%, gelb 5–15%, rot >15%.

---

## 7. Modellkonsensus (LLM-as-Judge)

> **Definition:** *Modellkonsensus* (Cross-Model Agreement) bezeichnet den automatischen Vergleich zweier unabhaengiger VLM-Transkriptionen desselben Faksimiles (Gemini Flash Lite + Gemini 3 Flash). Uebereinstimmung wird zeichenweise (CER) und wortweise (Jaccard Word Overlap) gemessen und 4-stufig klassifiziert (§4.3): `consensus_verified` / `consensus_moderate` / `consensus_review` / `consensus_divergent`. Uebereinstimmung belegt Konsistenz zwischen den Modellen und keine Korrektheit (§2.4); Divergenz markiert automatisch Stellen fuer menschliche Pruefung. Bis 2026-10-28 stand hier, dass die Transkription bei Uebereinstimmung mit hoher Wahrscheinlichkeit korrekt sei.

### 7.1 Architektur

```
Faksimile-Bild
    ├──→ Modell A: Gemini 3.1 Flash Lite (Ersttranskription, liegt vor)
    ├──→ Modell B: Gemini 3 Flash (unabhaengige Zweittranskription, verify.py)
    └──→ Judge: Claude (Claude Code Subagent mit Vision)
             Eingabe: Bild + Transkription A + B
             Ausgabe: Bewertung, korrigierte Version, Konsensus-Score
```

Der Judge folgt dem LLM-as-a-Judge-Paradigma (Gu et al. 2025, arXiv:2411.15594). `verify.py` schreibt `_consensus.json` inkl. vorbereitetem `judge_data`-Paket; die Judge-Rolle selbst laeuft als Claude-Code-Subagent, nicht im Skript. Eine frueher hier spezifizierte Kategorie `consensus_corrected` wurde nie implementiert — massgeblich ist die 4-Tier-Klassifikation (§4.3).

### 7.2 Wissenschaftliche Fundierung

| Behauptung | Stuetzende Evidenz |
|---|---|
| Korrekte Outputs konvergieren | ZHA25 (Consensus Entropy, ICLR 2026) |
| Accept/Abstain ist formalisierbar | RCO26 |
| Kreuzkorrektur mit Bild funktioniert | HUM24: 8.0% → 1.8% CER |
| Selbstkorrektur funktioniert NICHT | CRO25: 3.7–4.9x Verschlechterung |
| LLM-generated GT mit Ensemble: ~2–6% Error Rate | LLM-Generated-GT-Literatur |

### 7.3 Abgrenzungen

- **Konsensus ≠ Wahrheit:** Drei Modelle koennen sich auf denselben Fehler einigen (systematischer Bias) — daher manuelle Stichproben der `consensus_verified`-Objekte.
- **Judge ist nicht neutral:** Claude hat eigene Biases; der Judge-Prompt muss Abweichungen begruenden lassen, nicht "das bessere" auswaehlen.
- **Kosten sind real:** 3 Modelle ≈ 3x Basiskosten — gerechtfertigt, weil manuelle GT-Erstellung bei tausenden Objekten teurer waere.

Die Validierung (27 Objekte, §4.3) und die GT-Pipeline (18 Objekte, §7.1 im Forschungsteil) sind durchgefuehrt; Modellkonsensus laeuft seither selektiv als Pruefwerkzeug, nicht als Pflichtstufe fuer jeden Batch.

---

## 8. Agent-Verifikation (agent_verified)

*Implementiert in Session 18 (2026-04-02). Empirische Ergebnisse → `reports/cer-baseline-report-2026-04-02.md`.*

### 8.1 Motivation

Menschliches Review skaliert nicht ueber tausende Objekte; rein automatische Messung (quality_signals, Modellkonsensus) ist blind fuer Fehler, die nur im Bild-Text-Vergleich sichtbar werden (z.B. Fraktur-f/s-Verwechslungen, die echte Woerter ergeben). Agent-Verifikation schliesst die Luecke: Ein Claude-Vision-Agent vergleicht systematisch Faksimile gegen Gemini-Transkription — ein automatisierter Cross-Provider-Check mit Vision, die Operationalisierung von VbV (§5).

Im Drei-Status-Modell bezeichnet `agent_verified` die mittlere Stufe. Der Prüfvermerk kann Hinweise für die menschliche Nachprüfung liefern. Ob eine Lesung geändert wurde, lässt sich an der betroffenen Stelle vor und nach der Bearbeitung feststellen. Das Feld `estimated_accuracy` enthält eine Schätzung des Agenten. Für eine gemessene Zeichenfehlerrate braucht es einen Vergleich mit einer unabhängigen Referenz derselben Passage.

### 8.2 Technische Umsetzung

**Workflow:** Sub-Agent erhaelt Object-ID, Collection, Bildpfade → liest Seitenbilder aus dem lokalen Backup (`SZD_BACKUP_ROOT`) und die Transkription aus dem Pipeline-JSON → pro Content-Seite Bild-Text-Vergleich → Fehlerliste (Zitat, Korrektur, Schweregrad) → Korrekturen werden im JSON angewendet, Review-Metadaten geschrieben (API: `POST /api/approve` mit `status: "agent_verified"`, `serve.py`).

```json
"review": {
  "status": "agent_verified",
  "agent_model": "claude-opus-4-6",
  "errors_found": 2,
  "estimated_accuracy": 0.996,
  "edited_pages": [1, 3],
  "reviewed_by": "Claude Code Agent",
  "reviewed_at": "2026-04-02T..."
}
```

Parallelisierung: bis zu 4 Sub-Agents gleichzeitig (je 2 Objekte); ein Batch von 8 Objekten dauert ~3 Minuten.

### 8.3 Verhaeltnis zu den anderen Verfahren

| Verfahren | Vergleichsgrundlage | Persistenz | Abschnitt |
|---|---|---|---|
| Modellkonsensus | Text ↔ Text (2 VLMs) | `_consensus.json` | §4 + §7 |
| Verification-by-Vision | Bild ↔ Text (manuell) | nicht persistiert | §5 |
| **Agent-Verifikation** | **Bild ↔ Text (automatisch)** | **`review` im Ergebnis-JSON** | **§8** |

### 8.4 Empirische Ergebnisse

Bis Session 20: **44 Objekte** agent-verifiziert in 7 Batches — 22 fehlerfrei (97–100%), 18 mit 1–5 Fehlern (95–99.9%), 4 mit schweren Problemen (75–93%, Truncation oder tabellarisch). Hauptfehlertypen: Fraktur f/s + Nonsens-Halluzination, Kurrent-Verwechslungen, fremdsprachliche Vokale, Truncation bei grossen Objekten. Details → `reports/cer-baseline-report-2026-04-02.md`.

### 8.5 Edit-Tracking (ab Session 20)

Alle Korrekturen — vom Agenten wie vom Menschen (`serve.py`) — werden mit `edit_history` pro Seite gespeichert; das LLM-Original bleibt erhalten und ist im Frontend als Side-by-Side-Diff sichtbar (Tab "Korrekturen"):

```json
"edit_history": [{
  "original_transcription": "Text vor Korrektur",
  "edited_by": "Claude Code Agent",
  "edited_at": "2026-04-02T...",
  "source": "agent"
}]
```

Retroaktive Migration: `backfill_edit_history.py`. Frontend: `renderEditDiffView()` in `app.js`.

---

## Stand und offene Punkte (2026-06-10)

**Umgesetzt:** quality_signals v1.5 (kalibriert, drei aktive Review-Kriterien), Modellkonsensus-Validierung (27 Objekte), 3-Modell-GT-Pipeline (18 Objekte), Agent-Verifikation (44+ Objekte), Drei-Status-Review-Modell mit Edit-Tracking, Viewer-Integration. CER-Baseline ueber alle 9 Gruppen: <5% (Druck) bis ~10% (schwierige Handschrift/Tabellen) → `reports/cer-baseline-report-2026-04-02.md`.

**Offen:**
- Prompt-Wirksamkeits-Experiment (§3) — billig, nie ausgefuehrt
- `duplicate_pages`-False-Positive bei Color-Chart-Doppelfotografie
- Entscheidung, ob Doppeltranskription (Modellkonsensus) fuer weitere Bestandsteile gefahren wird
- Pseudo-Perplexity als Eskalationsstufe, falls Triage-Signale nicht mehr ausreichen

---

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

**Root Cause**: `run_sample_batch.py` hatte `--max-images` mit Default 5; das initiale Sample kappte alle Objekte auf 5 Bilder, und `transcribe.py --all` uebersprang sie spaeter (skip-if-exists). Das Chunking war **nicht** der Fehler. `diagnose_truncation.py` fand 97 betroffene Objekte: 24 `max5_truncated`, 18 `vlm_mismatch` (VLM lieferte weniger Seiten), 26 `zero_pages` (API-Fehler). **Fix**: Default auf 0 (kein Limit); `transcribe.py` speichert `metadata.input_image_count_total` zur Erkennung; Re-Transkription mit `--force --chunk-size 20`.

The two edits for `o_szd.1888` describe the approved five-page version at `0c5cd1c`. Compare the first and third pages of `results/werke/o_szd.1888_gemini-3.1-flash-lite-preview.json` immediately before and after `dcfaa23`. The expanded version omits the negation and restores the earlier word division. Both readings persist in the Page-JSON and TEI at `a9bccaa`. In `results/groundtruth/o_szd.1888_gt_draft.json` the first page has `consensus_3of3` even though one variant lacks the negation. The criterion in `pipeline/generate_gt.py` is pairwise character error below two percent across the normalized page. It allows disagreement at a specific word.

In the same revision, page 4 of `o_szd.194` retained an empty transcription. The earlier note explained that writing showed through from the front. The later note describes a blank verso. Identical text alone cannot establish that the earlier judgement informed the later reading. Both expanded objects lack the earlier object approval. That approval covered only the earlier scope. Reassessing a passage requires its previous reading and rationale alongside the corresponding scan. A subsequent blind agent reading and a second image check on 12 December 2026 confirmed the negation on scan 1 (printed page 75). Scan 3 (printed page 76) reads “erhoben — Hand —”. The earlier “erhobene Hand” would be an emendation. Only the negation on scan 1 entered the derived local corpus as an agent reading. No human approval was assigned.

### 9.8 Strukturfehler bei tabellarischen Layouts (Schweregrad: hoch)

Auf der Volpone-Notiz steht die Ziffernfolge „10340“ rechts auf Höhe der Zeile „Okt 37“. Im gespeicherten Text von `o_szd.1475` steht „10 340“ hinter „Aug 39“. Eine Auswertung nach Transkriptionszeilen würde die Zahl damit einem anderen Monat und Jahr zuordnen. Welche Zahlung die Notiz belegt, bleibt eine eigene historische Frage. Die Währungsabkürzung ist unsicher.

Das Problem der Zeilenzuordnung war bereits im Prüfbericht vom 2. April 2026 vermerkt. Im Ergebnis-JSON unter `results/korrespondenzen/o_szd.1475_gemini-3.1-flash-lite-preview.json` stehen `agent_verified`, vier gemeldete Fehler und eine leere Liste `edited_pages`. Daraus geht nicht hervor, welcher einzelne Fehler bearbeitet wurde. Der Textvergleich zeigt, dass die August-Zuordnung im Ergebnis-JSON, im Page-JSON und in beiden TEI-Exporten erhalten blieb. Auf Scan 3 erscheint derselbe Text nochmals, weil die Aufnahme die beschriftete Seite mit Farbkarte zeigt.

Die isolierte Gegenprüfung verbindet den METS-Bestand 1475 mit der Katalog-PID 1338 über drei paarweise bytegleiche Bilder. Die Arbeitsfassung von 1338 ordnet die Zahl der Oktoberzeile zu und behandelt die Farbaufnahme als weitere Ansicht. Beide Lesungen beziehen sich auf dieselbe Bildgrundlage. Vor einer Aggregation sind die Zeilenzuordnung, die Zahl der Aufnahmen und die Stückidentität getrennt zu prüfen. Der Fall belegt die mögliche Auswirkung einer Zeilenverschiebung. Häufigkeit, Ursache und Schwere im Vergleich zu anderen Fehlerarten wurden damit nicht gemessen.

---

## 10. Agententranskription als zweiter Erzeuger: Pilot 2026-11-10

Geprueft wurde, ob Claude-Code-Subagenten fehlende Seiten anstelle des Pipeline-Modells transkribieren koennen. Jeder Agent bekam den System-Prompt und die Gruppen-Instruktion im Wortlaut der Pipeline, den gespeicherten Objektkontext, Zusatzregeln aus [[transcription-guidelines]] und den bekannten Fehlerklassen (§9, Fehlersammlung Befunde 2 bis 5) und las nur lokale Ableitungen der Backup-Scans. Blind neu transkribiert wurden fuenf freigegebene Seiten (`o_szd.2213`, `o_szd.2296`, `o_szd.1083`, `o_szd.2846` je S. 1 mit Opus, `o_szd.100` S. 1 mit Sonnet).

Ergebnis gegen die freigegebene Fassung, Normalisierung nach [[transcription-guidelines]] §5, zeichengewichtete Levenshtein-CER: Agenten 6,1 Prozent, fruehere Gemini-Ausgabe 1,1 Prozent. Drei Einschraenkungen bestimmen die Deutung. Die Referenzen sind korrigierte Gemini-Ausgabe, uebernommene Lesungen und Konventionen (Klammeretiketten fuer Unterschriften, Zeileneinzug) zaehlen deshalb gegen jeden anderen Erzeuger. Mindestens zwei Referenzen enthalten sichtbare Lesefehler, an denen die Agentenlesung naeher am Bild liegt (`o_szd.1083`, `o_szd.2846`, Sichtpruefung der Session, nicht menschlich bestaetigt). `evaluate.cer()` misst mit `SequenceMatcher`, dessen Junk-Heuristik bei langen Texten die Ausrichtung verliert und CER-Werte ueber 1 erzeugt; fuer Vergleiche zwischen Erzeugern ist die Levenshtein-Distanz zu verwenden. Zusaetzlich trat eine bekannte Fehlerart auf, Ziffern-Normalisierung von Schreibmaschinen-„o“ zu „0“ (`o_szd.121`, Sonnet).

Das Weiterkriterium war damit nicht erfuellt, kein Agentenergebnis steht im Datenbestand. Ein belastbarer Vergleich braucht Referenzseiten, die nicht aus Gemini-Ausgabe hervorgegangen sind.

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

Der Katalog von SZD-split bestimmt den Header, der importierte Editorstand den bereits übernommenen Body. Fehlt dieser, dient die eingefrorene Basistranskription als Arbeitsquelle. Abweichende Prüfkopien bleiben eigene Zeugen. Bei mehreren Beschreibungen werden nur nach Ausschluss von Datensatzkennung, Kommentaren und Formatierungsleerraum gleiche Header übernommen. Unvereinbare Angaben bleiben nebeneinander nachgewiesen. Die abgetrennte TEI verweist für Beziehungen zu anderen Katalogeinträgen auf die zugehörige Datei und deren ID.

- Für Briefe und Konvolute sind Absender, Empfänger und Beilage am Stück zu prüfen. Aus einem Registereintrag über mehrere Stücke folgt keine individuelle Rolle. Für Altmann sind eingeschobene Fragmente und wiederholte Aufnahmen besonders zu prüfen.
- Bei Aufsätzen und Werken sind Druckseite, Spalte, Manuskriptblatt und zusätzliche Aufnahme auseinanderzuhalten. Die Auszeichnung `lb` setzt einen beobachteten Zeilenwechsel, `add` einen erkennbaren Zusatz voraus. Bei Belegen aus Geschäftsdokumenten muss die Zuordnung einer Zahl zu einer Zeile erhalten bleiben.
- Die diplomatische Lesung bleibt erhalten. Ergänzte Jahrhunderte stehen als unsichere Normalisierung neben der sichtbaren Kurzform. `unclear` hält eine fragliche Lesung fest. `gap` bezeichnet unter anderem fehlende Transkription oder unklare Zuordnung. Ein leerer Textabschnitt beweist kein leeres Blatt. Auch die Zählung textloser Seiten ohne `gap` umfasst explizit mit `space` gekennzeichnete Flächen.
- Die Editorregeln in `szd-teiCrafter/knowledge/annotation.md` unterscheiden Personen, Körperschaften, Orte und Daten. Werkbezüge und Briefrollen benötigen eine gesonderte Prüfung. SZDSTA bezeichnet Aufbewahrungsinstitutionen. Namen im Text und ihre Normalformen werden getrennt geprüft. Bei zweifelhafter Identität bleibt die Markierung ohne Verweis. Für Datierungen gilt die Datumsgrundlage der jeweiligen Quelle. Eine Datierung der Katalogbeschreibung darf nicht ungeprüft auf eine erwähnte Handlung übergehen.

### Wiederholung

Die privaten Eingaben und Ergebnisse liegen im Nachbarordner `szd-tei-review-20261212`. Die Verfahren schreiben neue Ergebnisdateien exklusiv. Für eine Wiederholung einen getrennten Standort mit derselben relativen Struktur und den geprüften Lesungen `reading-1338.xml` und `reading-3528.xml` verwenden. Der Stand der Arbeitskopien und die ursprünglichen Prüfsummen gehören zur Reproduktion. Die Skripte laufen aus dem Repository mit Python 3.11, lxml 5.3 und SaxonC-HE 13.1. Der Editor benötigt seine lokalen Playwright-Testabhängigkeiten.

1. `pipeline/audit_scan_inventory.py` mit dem TEI-All-RNG unter `szd-teiCrafter/docs/schemas/tei-p5-4.11.0` und Ausgabe `inventory.json` prüft die Ausgangsbestände. Die bekannten Befunde ergeben einen Fehlerstatus. `freeze_tei_inputs.py` sichert Hashes und Git-Stände. `tei_ingest_sources.py` erfasst Ingest-Listen. `audit_tei_layers.py` prüft die getrennten Fassungen. Die eingebetteten Regeln werden über `tei_embedded_rules.py` für genau diese RNG-Prüfsumme ausgewertet. Das projektspezifische ODD bleibt ausständig.
2. `build_tei_review.py` erzeugt candidate-v3. Danach `validate_tei_review.py` und `tei_review_report.py` mit dem jeweiligen Kandidatenordner als Argument aufrufen. `tei_scan_witnesses.py` sucht gleich lange Bildlisten mit paarweise identischen Bytes an allen bereits belegten Positionen. Nur übereinstimmende Alternativfolgen dienen zur Ergänzung. `build_tei_review.py --alternate` erzeugt candidate-v4. Beide Prüfschritte wiederholen. Die Ergänzungen sind begründete Zuordnungsvorschläge. Gleiche Längen und gemeinsame Teilfolgen garantieren keine korrekte Zuordnung der vorher fehlenden Bilder.
3. `check_review_overlap.py` prüft Bytegleichheit. `check_review_authorities.py` ermittelt GND-Treffer je Rolle und Vorschläge für abweichende Aufbewahrungsorte. Die direkten SZD-Kennungen stehen in `validation-v2.json`. Der Namenssuchlauf gibt mögliche Erwähnungen mit Position im normalisierten Seitentext zurück. Er ist auf mehrteilige Zeichenfolgen begrenzt und keine vollständige Annotation. Vollständige unabhängige Referenzen für Fehlerraten nach Annotationstyp, Zuordnung und Normalisierung fehlen.
4. `node pipeline/check_review_editor.mjs ../szd-tei-review-20261212/candidate-v4 --interactive` öffnet die isolierte Arbeitsliste. Ein lokaler Browserkontext stellt die Dateien und Bilder bereit und blockiert externe Zugriffe. Ohne den Schalter laufen die Verweisprüfung und der Browserdurchlauf mit Download und erneutem Öffnen. Ein zusätzliches Leerzeichen am Dateiende prüft Byteerhaltung. Für einen exportierten Einzeltext bleiben die relativen Pfade an den Paketstandort gebunden. Der Test lässt den produktiven Editor und seine Arbeitsliste unverändert.
5. `compare_edition_snapshots.py` trennt die Populationen unter `scopes` und dokumentiert Abweichungen je Kennung unter `differences`. Hersch und SZD sind Ausgangsprojekte der Agentic Edition Pipeline. Wiederverwendbar sind Inventar, Hashprüfung, XML-Validierung und Verweiskontrolle. Eingangsformat, Layout, Bildordnung, Editionsprofil und Rollenentscheidungen bleiben bestandsabhängig. Der historische Vergleich und der neuere Hersch-Checkpoint sind verschiedene Versionen. Das Verfahren misst weder eine vollständige Ausführung der späteren Vorlage noch Arbeitszeit oder vergleichende Erkennungsqualität.

### Fortsetzung mit candidate-v6

Die damalige Prüffassung candidate-v6 baut direkt auf candidate-v4 auf. Für die spätere Folge siehe [[transcription-verification#Bildprüfung der Notizbücher und des Typoskripts]]. Den Zwischenstand candidate-v5 wegen der übernommenen Kennung im Textkörper von 1475 und der irreführenden Bildbindung bei 672 nicht zur Auswertung verwenden. Eine weitere Ansicht desselben Blatts kann eine eigene Bildposition belegen, auch wenn sie keinen eigenen Seitenwechsel erhält. Der Abgleich mit dem SIDE-Katalog in `stage-comparison-v3.json` bezieht sich weiterhin auf v4.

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

1. `pipeline/reconcile_witnesses.py` liest die eingefrorene v9-Fassung, prüft die TEI-Dateien und bildet Prüfsummen der verfügbaren Bilder. `../szd-tei-review-20261212/witnesses-v9b.json.gz` enthält für jede Position die Verweise auf ältere Lesungen. Die Felder in `witnesses` sind Dateiindex, Fundstelle, Länge und SHA-256 des Textes nach Vereinheitlichung der Leerzeichen, Bildverweis, Art der Zuordnung und Quellenstatus. Die Originaldateien und Git-Objekte bleiben für den Wortlaut erforderlich. Unterschiede in der Auszeichnung können verschiedene Textprüfsummen ergeben.
2. Der Abgleich erfasst lokale Modellantworten, Varianten und Bearbeitungsverläufe, Page JSON, PAGE XML, frühere TEIs, Editorstände, Pilotlesungen, lokale Sicherungsdateien und die erreichbare Git-Geschichte der ausgewählten Verzeichnisse. `files` nennt auch Fehler und dokumentbezogene Prüfvermerke. `outside` zählt Einträge ohne Zielposition, darunter Hilfskennungen. Die beiden historischen XML-Dateien zu 2780 enthalten ein unzulässiges Steuerzeichen. Die Prüfung der bereits reparierten Arbeitsfassung bleibt davon getrennt. Es gab keine Suche in externen Sicherungen.
3. `pipeline/rebind_witnesses.py` erzeugt ausschließlich einen neuen Ordner. `collation.json` verzeichnet je Eingriff die Ausgangsdatei, die Aufnahme und die Herkunft. Für den geprüften Text von 2213 gilt die alte Freigabe nur für die damalige Fassung. V12 ordnet die Druckseiten 67 und 68 den Bildern 3 und 4 zu. Druckseite 66 auf Bild 2 bleibt offen. Bei 351 stehen zwei verschiedene Lesungen unter der alten Nummer 121. Bild 123 zeigt die unterstrichene 62. Die Bindung an das Bild ist hier besser belegt als die Lesung des jiddischen Wortlauts.
4. `pipeline/compare_witnesses.py` vergleicht dieselben Positionen in v9 und v12. Die Auswahl `flagged` bleibt auf v9 fixiert. Sie umfasst dort noch nicht am Bild beurteilte Positionen mit leerem Inhalt, Lücke oder Teillesung. Vier zusätzliche Farbaufnahmen ohne eigenen Seitenwechsel stehen separat in `witness-comparison.json`. `examined` zählt die in der neuen Fassung dokumentierten Eingriffe. Eine Markierung als leer in einem früheren Export ist keine Bildprüfung. Auch ein Text ohne explizite Lücke kann unvollständig sein.
5. Die Prüfungen der zweiten Leserunde mit `candidate-v12` wiederholen. Die Editorprobe umfasst die bisherige Auswahl und alle geänderten Objekte. Ihr Eingriff ist ein Leerzeichen am Dateiende. Sie prüft den Erhalt der XML-Fassung beim Export und Wiederöffnen. Die semantische Prüfung von Registeridentitäten, Lesungen und Eingriffen bleibt Aufgabe der Redaktion.

Für die Fortsetzung zuerst die Quellverweise und den Bildausschnitt prüfen. Bei 939 hat der ältere Parser Fehler hinterlassen, die in der Folgedatei als leere Seiten erscheinen. Bei 3375/2 ist hingegen ein maschineller Text bereits entfernt worden. Das Bild zeigt die durchscheinende Vorderseite. Eine pauschale Rückübernahme würde dort einen Fehler erneut einführen. Die in v12 noch offenen Einfügungsfolgen bei 76 und der Zettel auf 71/48 sind Gegenstand der anschließenden Bildprüfung. Die bisherige Sammlung von Hinweisen über PID-Grenzen bleibt separat.

### Bildprüfung der Notizbücher und des Typoskripts

Die getrennte Arbeitsfassung candidate-v13 setzt auf v12 auf. `pipeline/review_scan_sequence.py` prüft die Ausgangsdateien und Bildprüfsummen. Es schreibt die am Material bestimmten Seitenmengen nach `visual-review.json`. Die Regel für 939 beschreibt die gesichtete Folge und gilt nur für diese Aufnahmeversion. Die Durchsicht der Kontaktbögen, vergrößerten Ausschnitte und Kontrastansichten erlaubt eine vorläufige Einordnung. Sie belegt weder die Absicht, ein Blatt leer zu lassen, noch die vollständige Lesbarkeit. Bei 939/344 steht eigene Handschrift über durchscheinender Maschinenschrift. Auf 427 wiederholt die Aufnahme mit Farbkarte das Bild 425.

Bei 71 gehören die früheren Textabschnitte 36 bis 46 jeweils zum nächsten Bild. Die frühere Lesung 47 bleibt in v12 als Variante zu Bild 46 erhalten. Auf 48 ist ausschließlich der um 180 Grad gedrehte Zettel separat erfasst. Aufnahme 52 zeigt dieselbe Notiz. Bei 76/42, 45, 48, 50 und 52 bis 54 sind einzelne Passagen mit offenen Rändern erfasst. Die historischen Einfügungsketten bleiben im Quellenbestand. Die Bleistiftnotiz auf 51 ist unsicher.

Wiedereinstieg über `candidate-v13/scan-coverage.json`. Die Auswahl `still_unclassified` umfasst die noch ungeklärten Positionen der v12-Prüfliste. Die Kennzeichen `prior_parser_failure` und `literal_marker` beschreiben getrennte, teils überlappende Sachverhalte. Letzteres bezeichnet die Zeichenfolge [?] im Bestandstext. Technische Bildausfälle stehen unter `scan_missing` und `scan_damaged`. Die TEI-Lücken der als beschriftet erkannten Aufnahmen sind weiterhin zu prüfen. Für die Textzeugen die Objektkennung und Position in `witnesses-v9b.json.gz` nachschlagen, für die zwischenzeitlichen Korrekturen in `candidate-v12/collation.json`. Die Validierungsfolge ist dieselbe wie für v12 mit dem neuen Ordnernamen. Der v12-spezifische Vergleich bleibt unverändert.

## Offline base TEI export

Run `python pipeline/export_base_corpus.py INVENTORY TEI_ALL_RNG NEW_DIRECTORY` after the scan audit above. Supply a local TEI All Relax NG schema, for example `schemas/tei_all.rng` from the Agentic Edition Pipeline. The export uses the audited results and the same backup on this machine. It builds a minimal page representation in memory and calls `export_tei.build_tei`. Earlier Page-JSON files, layout zones, entity enrichment and release decisions are outside this export.

Each physical page has a page break. A relative graphic link points to a local image when available. Missing readings, placeholders and ambiguous assignments produce explicit gaps. A catalogue object without a known page sequence has a gap of unknown extent. A stored blank or colour chart with no text stays empty. The manifest records these cases separately, including control character replacements, excluded page numbers, original review status and source and output hashes. Text presence and schema validity say nothing about the correctness of a reading.

The optional `--readings FILE` takes a JSON object keyed by object ID. Each array entry identifies a scan, the source JSON and image SHA-256 values, a unique before string, its replacement and the agent evidence. The export checks those anchors and records the edit in the manifest. It leaves the original transcription unchanged. Only a completed run with its manifest is usable.

## Eingefrorene menschlich bestätigte Vergleichsfassungen

```sh
python pipeline/freeze_confirmed_reference.py --inventory INVENTAR --out REFERENZ --include-text
```

Das Skript bindet die im Inventar bestätigten Ergebnisdateien an ihren SHA-256-Stand. Der Export enthält pro Scan die Referenzlesung, den Rohtext soweit archiviert, die Bildbindung und getrennte Hashes für Rohtext und normalisierten Text. Die Bindung prüft die gespeicherte Scan-ID gegen das vorhandene lokale Bild und sichert dessen Hash beim Einfrieren. Der HTR-Stand enthält keinen historischen Bildhash für einen Identitätsabgleich. Die CER-Normalisierung folgt der bestehenden Auswertung. Fehlt die archivierte Modellfassung, kennzeichnet der Export die Verwendung der unverändert bestätigten Fassung als Annahme. Aus einem Freigabestatus allein lässt sich keine unabhängig erstellte Lesung ableiten.

Für neue Vergleiche denselben Bildausschnitt in Referenz, archivierter Modellfassung und neuer Lesung verwenden. Unsichere Bereiche oder widersprüchliche Bildbindungen bleiben sichtbar. Die Referenzdatei mit den Texten liegt im lokalen Arbeitsbestand.

## Gepaarter Vergleich auf eingefrorenen Textregionen

```sh
python pipeline/score_frozen_regions.py --reference REFERENZ --candidates LESUNGEN --regions REGIONEN --out BERICHT
```

Eine Vergleichsregion hat eine Objekt-ID, eine physische Scan-Nummer und eine Regions-ID. `LESUNGEN` enthält `format: szd-region-candidates-v1` und das Array `readings` mit `object_id`, `scan`, `image_sha256` und `text` je Lesung. Das bei der Bildzuweisung protokollierte SHA-256 gehört zur jeweiligen Lesung. `REGIONEN` enthält `format: szd-region-alignment-v1`, die SHA-256-Werte von Referenz- und Lesungsdatei als `reference_sha256` und `candidate_sha256` sowie `region_selection`. `predeclared` bezeichnet vor der Lesung festgelegte Regionen. `post_reading_exploratory` kennzeichnet die nach Sichtung der Ausgaben ausgewählte Probe.

Das Array `regions` nennt je Eintrag `object_id`, `scan`, `region_id` und `image_sha256`. Unter `spans` geben `reference`, `baseline` und `candidate` jeweils Start und exklusives Ende als nullbasierte Zeichenoffsets der unnormalisierten Texte an. Ein bewusst als fehlend beurteiltes Segment der archivierten Ausgabe oder der neuen Lesung erhält `null` und geht als Löschung ein. Ein ungelöster Fall erhält `exclude` mit `unresolved_reading`, `unresolved_alignment` oder `outside_scope` anstelle von `spans`. Die Region am Faksimile bestimmen und erst dann die drei Textintervalle zuordnen.

Das Skript prüft die Orts- und Hashbindung bis zur aktuellen lokalen Bilddatei, die Verfügbarkeit der archivierten Modellfassung und überlappende Textintervalle. Es summiert die Levenshtein-Distanzen beider Fassungen über dieselben auswertbaren Regionen und teilt sie jeweils durch deren gemeinsame Referenzzeichenmenge. Der Bericht enthält Fallzahlen, Ausschlussgründe und die Anzahl verbesserter, verschlechterter und unveränderter Regionen. Ein technischer Fehler in einzelnen Regionen ergibt einen Bericht und Rückgabecode 2. Der Bericht bleibt lokal und enthält keine Lesungen. Die Referenz ist die menschlich kollationierte Modellausgabe. Die historische Identität der Bilddatei zum Zeitpunkt der archivierten HTR bleibt ungeprüft.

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

Bei Zweigs Handschrift liegt eine weitere Grenze. Die Projekt-Reviewer:in hält im [Issue zur Expertenrückfrage](https://github.com/chpollin/szd-htr-ocr-pipeline/issues/2) fest, dass sie einzelne Passagen schwer oder gar nicht lesen kann, und nennt zwei Personen für Rückfragen. Das betrifft einzelne Stellen und stellt ihre übrigen Prüfungen nicht in Frage. Bei `o:szd.2215` ist der Druck freigegeben, während handschriftliche Zusätze offen sind. Der Objektstatus zeigt das nicht an.

Eine zusätzliche blinde Vergleichstranskription wurde am 2026-12-17 erwogen und verworfen, weil dafür niemand zur Verfügung steht. Berichtet wird die CER gegen die menschlich korrigierte Referenz, mit Umfang, Auswahl und dem Hinweis, dass die Prüfung an der Modellfassung erfolgte.

## Normalisierungsprofil und Aggregation der CER (Entwurf)

Dieser Abschnitt ist ein Vorschlag und im Code nicht umgesetzt. Er stand bis zum 2026-12-10 nur im Vault-Projektdokument zu SZD-HTR und wurde an diesem Tag hierher übernommen. Formuliert wurde er für die korrekturbasierte CER am Exilbrief-Konvolut ([[dia-xai-integration]] §6). Über Profil, Aggregation und Vergleichsmenge entscheidet die Projektleitung, die offenen Punkte stehen in [[plan]] unter „Offene Entscheidungen und Abhängigkeiten“.

### Umgesetzter Stand

- `evaluate.normalize_text` normalisiert nach [[transcription-guidelines]] §5, also Unicode NFC, Whitespace, Zusammenfügen der Silbentrennung, Zeilenumbrüche und Entfernung des Markups. Langes s, Ligaturen und kombinierende Diakritika behandelt die Funktion nicht eigens, und die Berichte nennen keine Version der Normalisierung.
- `pipeline/report_cer_confirmed.py` misst die Levenshtein-Distanz nach `normalize_text` und teilt die über alle Seiten summierte Distanz durch die Zeichenzahl des bestätigten Textes, also ein zeichengewichtetes Mittel.
- `pipeline/report_cer_from_edits.py` applies the same normalization and Levenshtein distance to edited pages only, grouped by correction source. Both reports count insertions on pages with an empty reference. A zero denominator leaves the rate undefined. The comparison measures changes to an existing transcription. It cannot establish independent recognition accuracy.
- Die ursprüngliche Modellhypothese bleibt je Seite erhalten, weil `transcription_llm` beim ersten Eingriff gesetzt und danach nicht überschrieben wird (Snapshot-first, [[specification]] FR-05). Der zeichengenaue Vergleich liegt damit je Seite in `transcription_llm` und `edit_history` vor.

### Vorgeschlagenes Normalisierungsprofil

Für die Differenzberechnung ist ein versioniertes Normalisierungsprofil vorgesehen. Es legt fest, wie Unicode-Normalisierung (NFC), langes s, Ligaturen, kombinierende Diakritika, Whitespace und Interpunktion behandelt werden, und modernisiert historische Zeichen nicht stillschweigend. Jede Abbildung eines Zeichens auf ein anderes steht als benannte Regel im Profil, und jeder CER-Bericht nennt die Profilversion, mit der er gerechnet wurde. Das Profil muss mit [[transcription-guidelines]] §2.6 abgestimmt werden, wonach ein langes s in der Pipelineausgabe, wo die Vorlage ein normales s hat, als Fehler zählt.

### Editorisches Ziel und Evaluationsziel

Das editorische Ziel ist, das Material in einen geprüften Zustand zu überführen. Das methodische Evaluationsziel ist eine belastbare Aussage über die Leistung der Pipeline. Die Korrekturdaten dienen beiden Zielen, ihre Auswertung folgt aber verschiedenen Regeln. Für die Evaluation sind vorgeschlagen:

- Mikromittel (zeichengewichtet über alle Seiten) und Makromittel (ungewichtet über die Auswertungseinheiten) werden nebeneinander berichtet.
- Konfidenzintervalle entstehen über einen Bootstrap auf Briefebene. Vermutlich ist der Brief die Ziehungseinheit, weil die Seiten eines Briefes von derselben Hand, auf demselben Papier und im selben Modellaufruf entstehen und deshalb nicht unabhängig sind.
- Ausgewertet wird stratifiziert nach Prompt-Gruppe und Sprache (Befund 1), zusätzlich nach Hand und Schrifttyp.

Externe Benchmarks (Befund 1) begründen für das Projekt nur die Vorauswahl einer Verfahrensklasse. Maßgeblich bleiben die stratifizierte Projektprobe, die korrekturbasierte CER und der direkte Vergleich am Faksimile.

### Anchoring und blind transkribierte Vergleichsmenge

Wer die Modelltranskription vor dem Faksimile sieht, kann an plausible Lesarten gebunden werden ([[editorial-methodology]], Erkenntnisgrenzen der Qualitätsmessung). Korrigierte Transkriptionen taugen als Referenzdaten deshalb nur so weit, wie Prüfverfahren und Umfang der Prüfung dokumentiert sind. Vorgeschlagen ist eine nach Hand, Schrifttyp und Hauptsprache stratifizierte Teilmenge, die unabhängig vom Pipeline-Output am Bild transkribiert wird, um den Anteil übernommener Modellfehler abschätzen zu können. Dieselbe Menge würde den Maßstab liefern, den §10 für einen zweiten Erzeuger vermisst, und ließe sich mit `pipeline/score_frozen_regions.py` regionsweise gegen eine unabhängig erstellte Referenz messen.

### Offene methodische Entscheidungen

| Gegenstand | Offene Entscheidung |
|---|---|
| Kanonisierung | Versioniertes Normalisierungsprofil für Unicode, historische Zeichen, Whitespace und Interpunktion |
| Anchoring | Verfahren und Auswahl der blind transkribierten Vergleichsmenge |
| Stratifizierung | Verbindliche Merkmale für Hand, Schrifttyp und Sprache |
| Aggregation | Berichtsstandard für Mikro- und Makromittel sowie Konfidenzintervalle |
| Korrekturartefakte | Form der publizierbaren Objekt-Diffs und ihrer Provenienz |
| Referenzqualität | Umgang mit fehlendem Inter-Annotator-Agreement ([[transcription-guidelines]], offene Frage zum Inter-Annotator-Agreement-Test) |
