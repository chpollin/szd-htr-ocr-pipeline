---
title: "Governance"
aliases: [expert-in-the-loop, "Expert-in-the-Loop", "Wer prueft was"]
project:
  name: "SZD OCR/HTR Pipeline"
  repository: "https://github.com/chpollin/szd-htr-ocr-pipeline"
method:
  name: "Promptotyping"
  url: "https://dhcraft.org/Promptotyping/"
status: active
created: 2026-08-07
updated: 2026-12-25
type: concept
related:
  - "[[transcription-verification]]"
  - "[[transcription-guidelines]]"
  - "[[review-findings]]"
---

# Governance: Wer entscheidet und prüft was

## Entscheidungsbefugnisse

- `approved` und `gt_verified` setzen ausschließlich Menschen, nachdem sie das Objekt am Faksimile gegengelesen haben. Ein Agent setzt diese Status nicht, auch nicht im Auftrag. Eine Korrektur setzt nie einen Status, auch keine menschliche. Freigegeben wird nur über „Approve“ oder „GT Verify“, und beide verlangen im Viewer einen von der prüfenden Person bestätigten Namen (`tests/test_trust_tiers.py`, `tests/test_viewer_browser.py`). Wer die Review-API unmittelbar aufruft, könnte die Grenze umgehen, sie bleibt dort Arbeitsregel.
- Eine Freigabe zurücknehmen darf, wer sie auch setzen darf. Ein Agentenlauf ersetzt keine menschliche Freigabe, `serve.py` lehnt das ab.
- `agent_verified` setzt nur die Agent-Verifikation und schreibt dabei Modellkennung, Befunde und Änderungsquelle mit ([[transcription-verification]] §8).
- Absätze mit **[J]** stammen von der Projekt-Reviewer:in und werden von Agenten weder umformuliert noch korrigiert. Eine abweichende Nachprüfung steht als **[C]**-Absatz darunter ([[review-findings]]).
- Das Review-Modell, das Label-Vokabular, editorische Regeln in [[transcription-guidelines]] und Modellwechsel entscheidet die Projektleitung; Agenten bereiten diese Entscheidungen mit nachrechenbaren Befunden vor und führen sie in [[plan]] als offen.
- Vergangene Journaleinträge werden nur in einer Verdichtung nach der Vorlage Journal umgeschrieben, die ihren Vorgängerstand nennt.

## Expert-in-the-Loop: Wo ist welche Expertise nötig?

Leitfrage: *Nicht* "braucht die Pipeline einen Menschen?" — das ist beantwortet — sondern **welchen Menschen an welcher Stelle**. "Expert-in-the-Loop" ist im Projektumfeld (vgl. coOCR HTR) bislang als eine Rolle gefuehrt. Beim tatsaechlichen Durcharbeiten zerfaellt sie in mehrere, die sich nicht gegenseitig vertreten koennen.

Abgrenzung: [[transcription-verification]] beschreibt die *Verfahren* der Qualitaetsmessung, [[transcription-guidelines]] die *Konventionen*. Hier geht es um die **Zuordnung von Kompetenz zu Entscheidung** — welche Frage darf wer beantworten.

Urheberschaft wie in [[review-findings]]: **[J]** = Projekt-Reviewer:in, Universitaet Salzburg (fachliche Beobachtung), **[C]** = Claude (maschinelle Nachpruefung, Kommando jeweils angegeben).

---

## 1. Zwei Achsen, die regelmaessig verwechselt werden

**[J]** Es gibt einerseits die **technische Umsetzung** und andererseits das **inhaltliche Reviewen**. Beim inhaltlichen Reviewen stoesst man sehr schnell an Grenzen, wo Detailwissen gefragt ist — zum Beispiel, mit welchen Personen hier korrespondiert wird. Auch palaeographische Kenntnisse sind nicht zu unterschaetzen, etwa Kurrent lesen zu koennen.

**[C]** Die beiden Achsen sind im Projekt bisher nicht getrennt modelliert. Das Review-Modell (CLAUDE.md, Stand 2026-06-10) kennt drei Status — Mensch-geprueft, Agent-geprueft, Ungeprueft — aber nur *eine* Sorte Mensch. Wer im Viewer auf "Approve" klickt, macht damit die Aussage "am Faksimile gegengelesen, gilt als Ground-Truth-faehig", unabhaengig davon, ob die betreffende Seite Typoskript oder Kurrent war und ob die Personennamen darin ueberpruefbar waren. Die Kompetenz, die eine Freigabe traegt, wird nicht mitgeschrieben.

---

## 2. Vier Kompetenzen

| Kompetenz | Beantwortet die Frage | Ohne sie passiert |
|---|---|---|
| **Technisch** (Pipeline, Prompt, Export) | Laeuft der Schritt korrekt, ist das Format valide, greift die Regel? | Stille Datenfehler, kaputte Exporte |
| **Palaeographisch** (Kurrent, Schriftentwicklung, Hand Zweigs) | Steht da wirklich das, was das Modell liest? | Falschlesungen werden als geprueft bestaetigt |
| **Prosopographisch / fachlich** (Zweig-Netzwerk, Werkkontext, Zeitgeschichte) | Ist der Eigenname, das Datum, der Werktitel plausibel? Wer ist "R."? | Plausibel klingende Halluzinationen ueberleben |
| **Editorisch** (Annotationsprotokoll, TEI/METS-Semantik) | Ist die Auszeichnung protokollkonform und exportfaehig? | Marker-Wildwuchs, unbrauchbares Zielformat |

Die vier sind selten in einer Person vereint, und — das ist der Punkt — sie sind **an unterschiedlichen Pipeline-Stellen** noetig.

---

## 3. Routing: Entscheidung → Kompetenz

| Pipeline-Stelle | Konkrete Entscheidung | Noetige Kompetenz |
|---|---|---|
| Gruppenzuordnung (`resolve_group()`) | Ist das Konvolut oder Korrespondenz? | Editorisch (+ fachlich bei Grenzfaellen) |
| Prompt-Entwurf, Objekt-Overrides | Welche Anweisung braucht dieser Dokumenttyp? | Technisch + editorisch |
| `quality_signals` / Triage | Welche Signale sind aussagekraeftig? | Technisch, gegen Messwerte |
| **Approve auf Typoskript** | Stimmt die Transkription? | Sorgfalt; Deutsch/Englisch. **Kein** Kurrent noetig |
| **Approve auf Kurrent-Handschrift** | Stimmt die Transkription? | **Palaeographisch** — sonst wertlos |
| **Eigennamen, Datierung, Adressaten** | Wer ist gemeint, stimmt das Datum? | **Prosopographisch** — Nachschlagen reicht oft nicht |
| Markup setzen ({}, ~~~~, [quer:] …) | Einfuegung oder Rauschen? Marginalie oder Nachsatz? | Editorisch + palaeographisch |
| GT Verify (Tier 0) | Zeichengenaue Freigabe als CER-Referenz | Palaeographisch **und** editorisch |

Ablesbar: Die technische Kompetenz sitzt fast vollstaendig **vor** der Transkription, die inhaltlichen Kompetenzen fast vollstaendig **danach**. Das Projekt hat den vorderen Teil gut ausgebaut und den hinteren an zwei Knoepfen haengen, Approve und GT Verify.

---

## 4. Warum das nicht theoretisch ist

**[C]** Drei Auszaehlungen vom 2026-08-07, alle offline nachrechenbar:

**Der Flaschenhals ist real.** Der weitaus groesste Teil der Katalogobjekte ist ohne jeden Review, ein kleiner Teil agent-geprueft und ein noch kleinerer mensch-geprueft (`approved`). Quelle der Zahlen ist `docs/catalog.json`, auszuzaehlen mit dem Befehl unten. Am 2026-10-30 ergab er bei 2.452 Objekten 52 mensch-geprueft, 85 agent-geprueft und 2.315 ohne Review, die Triage-Liste (`needs_review` und noch ungeprueft) umfasste 298 Objekte. Die urspruengliche Fassung dieses Absatzes nannte 21 mensch-gepruefte Objekte; der Katalog im Commit `eccb8dc` vom 2026-08-07 weist bereits 44 aus, die Zahl war also schon damals falsch.

```bash
python -c "import json,collections; o=json.load(open('docs/catalog.json',encoding='utf-8'))['objects']; print(collections.Counter(x.get('reviewStatus') or '-' for x in o))"
```

**Palaeographie ist der teuerste Engpass.** Kurrent liegt bei 90–95% Genauigkeit gegenueber 99%+ bei Druck (`reports/cer-baseline-report-2026-04-02.md`), mit systematischen Verwechslungen (h↔I, n↔u, r↔v, L↔B, St↔H, f↔s). Eine Freigabe ohne Kurrent-Kompetenz ist auf diesen Seiten nicht neutral, sondern **schaedlich**: sie zementiert 5–10% Fehler als Ground Truth und verfaelscht damit genau die CER-Referenz, gegen die alles andere gemessen wird. Ungeprueft waere besser als falsch geprueft.

**Auszeichnung der Labels.** Ein nicht konvertierter Marker kann im Quelltext erhalten bleiben. Für eine Abfrage nach dem zugehörigen TEI-Element fehlt dann die strukturelle Kennzeichnung. Die folgende frühere Auszählung misst die Umwandlung von Labels. Über die damals untersuchten Ergebnis-JSONs kommen 388 Label-Marker in 68 verschiedenen Schreibweisen vor. `marker_enrich.py` konvertiert davon genau drei Labels (`[Stempel:]`, `[Poststempel:]`, `[Marginalie:]`) = 28 Vorkommen, also **7%**. `[Marginalie:]` — der einzige im Annotationsprotokoll §3.5 dokumentierte Rand-Marker — kam in dieser Auszählung **null Mal** vor; das Modell schreibt stattdessen `[Randnotiz links:]` (51×) und 79 weitere Rand-Varianten. 27 Labels sind Einzelfaelle, reine Ad-hoc-Erfindungen des Modells.

```bash
python -c "import json,re,collections,pathlib; pat=re.compile(r'\[([A-Za-zÄÖÜäöü][^:\]\n]{0,24}):'); c=collections.Counter(m.group(1).strip() for p in pathlib.Path('results').rglob('*.json') if not p.name.endswith(('_layout.json','_page.json')) for pg in (json.loads(p.read_text(encoding='utf-8')).get('result') or {}).get('pages') or [] for m in pat.finditer(pg.get('transcription') or '')); print(sum(c.values()), len(c), c.most_common(15))"
```

Die Ursache war eine **unbesetzte Rolle**: Bis zum 2026-12-25 hatte niemand entschieden, welche Labels gelten, das Modell füllte die Lücke mit Improvisation. Seither sind Abbildung, Unterschrift, Stempel und Randnotiz geregelt, und der System-Prompt verbietet andere Klammern ([[transcription-guidelines]] §3.1, §3.5, §4.2, §4.5). Der Bestand ist noch nicht angepasst.

---

## 5. Konsequenzen

**Triage nach Kompetenz, nicht nur nach Signal.** Die Filterung im Katalog bietet Qualitaetssignale an (`page_length_anomaly` usw.). Was fehlt, ist die Frage "was kann *ich* freigeben?". Gruppe B (Typoskript) und H (Zeitungsausschnitt) sind ohne palaeographische Ausbildung pruefbar, Gruppe A und I ueberwiegend nicht. Eine Sicht "prueffaehig ohne Kurrent" wuerde den Engpass entzerren, ohne die Qualitaet zu senken.

**Der Review-Status sollte seine Grundlage mitfuehren.** `review.reviewed_by` haelt fest, *wer* geprueft hat, aber nicht *woraufhin*. Ein Feld in der Art von `review.basis` (`transkription` / `palaeographie` / `prosopographie`) wuerde sichtbar machen, dass eine Seite zwar zeichengenau gelesen, der Adressat aber nicht verifiziert wurde. Offen: ob das den Review-Workflow zu schwerfaellig macht — Entscheidung Projektleitung.

**Prosopographie braucht eine eigene Runde.** Personennamen sind weder vom Modell noch von der Transkriptionspruefung abgedeckt: Wer "Gieser" liest, kann zeichengenau richtig liegen und trotzdem eine Person meinen, die es nicht gibt. Diese Pruefung ist von der Transkription **entkoppelt** und laesst sich sinnvoll erst nach der Zeichenpruefung ansetzen — sie gehoert eher in die nachgelagerte TEI-Annotation (teiCrafter) als in diesen Viewer.

**Ein Label braucht eine Entscheidung, bevor das Modell es setzt.** Ohne sie erzeugt jeder Lauf neue Formen (§4). Offen sind noch Labels für Briefkopf und Adressseite.

---

## 6. Offene Fragen

1. Gibt es im SZD-Umfeld ueberhaupt Kurrent-Kompetenz mit Kapazitaet, oder muss das Ziel fuer die Handschriften-Gruppen von "geprueft" auf "als ungeprueft gekennzeichnet" gesenkt werden?
   **[C]** Teilantwort 2026-12-17: Nach dem [Issue zur Expertenrueckfrage](https://github.com/chpollin/szd-htr-ocr-pipeline/issues/2) kennen zwei Personen im Umfeld Zweigs Hand. Einzelne Stellen lassen sich seit dem 2026-12-25 im Viewer als Rueckfrage markieren ([[specification]], Rückfragen). Kapazitaet fuer eine eigene Transkription besteht nach Auskunft der Projektleitung nicht. Die Projekt-Reviewer:in kennt die Hand aus ihren Pruefungen und fragt nur bei einzelnen Stellen nach. Die noetige Kompetenz ist dort die Vertrautheit mit Zweigs Hand, allgemeine Kurrent-Kenntnis deckt sie nicht ab. Befunde in [[evaluation-results]], Abschnitt „Reichweite der menschlichen Pruefungen".
2. Ist ein zweistufiges Approve sinnvoll (Transkription geprueft / Sachverhalt geprueft) oder ueberfrachtet das den Workflow?
3. Kann die Agent-Verifikation ([[transcription-verification]] §8) palaeographisch schwierige Seiten wenigstens *vorsortieren*, damit die knappe Kurrent-Zeit nicht auf einfache Seiten faellt?
4. Welche Labels kommen zu den am 2026-12-25 entschiedenen hinzu, etwa für Briefkopf und Adressseite, oder bleibt die Liste geschlossen?
