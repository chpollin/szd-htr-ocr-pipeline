# SZD-HTR

Transcription and review of the Stefan Zweig estate at the [Literaturarchiv Salzburg](https://www.literaturarchiv.at/), an experimental sub-project of [Stefan Zweig Digital](https://stefanzweig.digital/).

**[Live viewer and catalogue](https://chpollin.github.io/szd-htr-ocr-pipeline/)**

A vision language model transcribes the digitised manuscripts, letters, typescripts and personal documents. The viewer shows each transcription beside its facsimile and says for every object how far it has been checked. People correct and approve the text in the same viewer, run locally.

SZD-HTR is a research prototype developed with coding agents, not a finished or supported product. Most transcriptions are unreviewed machine output and need checking before any reuse. It is also an experiment in how far Promptotyping can build a complete Digital Humanities pipeline, see [How this was built](#how-this-was-built) and [`knowledge/editorial-methodology.md`](knowledge/editorial-methodology.md). Feedback belongs in the [issues](https://github.com/chpollin/szd-htr-ocr-pipeline/issues).

## Start

What do you want to do?

| Task | Needs | Start here |
|---|---|---|
| Read the transcriptions, find objects by title, shelf mark or PID | a browser | [Live viewer](https://chpollin.github.io/szd-htr-ocr-pipeline/) |
| Correct and approve transcriptions | Git, Python | [Set up the review tool](#set-up-the-review-tool) |
| Export Page-JSON, METS/MODS, PAGE XML, TEI | Git, Python, layout data for PAGE XML | [Export](#export) |
| Transcribe objects | additionally the image backup, a key and a model of the Gemini API | [Transcribe](#transcribe) |

### Checking a transcription against the facsimile

Open [SZ-AAP/B1.111, 26 October 1937](https://chpollin.github.io/szd-htr-ocr-pipeline/#view/o_szd.701_gemini-3.1-flash-lite-preview/1) and compare the first page with the transcription. Check how the handwritten insertion appears in the text and read the review status before quoting it.

For [SZ-AAL/B1.124](https://chpollin.github.io/szd-htr-ocr-pipeline/#view/o_szd.3049_gemini-3.1-flash-lite-preview/1), compare the date on the first page with the catalogue title. The transcription reads “6. May”. The model received 1941 in both the title and the date field of its [input context](https://github.com/chpollin/szd-htr-ocr-pipeline/blob/52f695a2596f7606ae0b5adcbdefa3be8f84338d/results/autographen/o_szd.3049_gemini-3.1-flash-lite-preview.json#L26). Cite the catalogue for the supplied year and the page for the wording.

### Approach

The pipeline combines a layered prompt system with automated quality assessment.

1. Context resolution. TEI-XML metadata provides title, language and object type. One of nine prompt groups is assigned automatically (handwriting, typescript, form, short text, tabular, galley proof, convolute, newspaper clipping, correspondence).
2. VLM transcription. All facsimile images of an object plus a tailored prompt are sent to the model. Large objects are chunked and merged.
3. Quality signals. Rule-based signals (page-type classification, duplicate detection, language consistency and others) flag objects for manual review.
4. Verification. Agent-based checks compare each transcribed page against its facsimile image, and human review happens in the local workspace (see [Trust tiers](#trust-tiers-and-verification-provenance)). Cross-model consensus (Flash Lite and Flash, Claude as judge) was run on a stratified sample in April 2026 and remains a selective diagnostic. It measures agreement between models, which says nothing about correctness when models share an error, so it sets no trust tier.

Transcription is diplomatic, without normalisation. Markup: `[?]` uncertain, `[...]` illegible, `~~...~~` struck through, `{...}` insertion. The full rules are in [`knowledge/transcription-guidelines.md`](knowledge/transcription-guidelines.md).

### Trust tiers and verification provenance

Every object records how far it has been checked and by which instance. Four tiers live in the `review` block of the result JSON. They are stored states, never derived from a score.

| Tier | `review.status` | Source |
|---|---|---|
| 0 | `gt_verified` | Character-exact human verification against the facsimile, ground-truth capable |
| 1 | `approved` | Human expert review in the workspace |
| 2 | `agent_verified` | Claude Vision sub-agent compares each page against its image |
| 3 | no `review` block | Machine transcription only, not yet checked |

Until 24 December 2026, saving a correction automatically set the whole object to `approved`. Those records cannot distinguish a correction from an explicit approval after checking every page. The catalogue counts recorded review status.

Since 25 December 2026, a correction alone never assigns a higher tier. Saving stores the text, and only Approve or GT Verify makes an object human-checked. What a later correction does to a tier that is already set:

- An unchecked object stays unchecked.
- An approved object stays approved, with the name and time of that approval. The viewer adds the note "Danach korrigiert" (corrected since) until someone approves it again.
- A `gt_verified` object falls back to `approved`, because the confirmed characters have changed, until someone confirms it again with GT Verify.
- An agent-checked object stays agent-checked and is marked as corrected since.

Apart from the tier, a page can carry queries to somebody who knows the handwriting (`consult` in the result file). A query says which passage is open and keeps its answer. An approved object can have open queries.

Some early approvals carry `reviewer_recorded: false`. Until July 2026 the review tool entered a fixed name, so the data do not show who checked these objects. They keep their stored tier, the viewer shows and counts them separately, and they are left out of the human-checked count and the error rate until someone approves them again under their own name.

`needs_review` from the quality signals is not a tier. It is a triage hint inside tier 3, set by the rule-based signals, and it says what to look at first rather than how reliable a text is. The display layer (`docs/app.js`) groups tiers 0 and 1 as "human-checked"; the stored values keep them apart.

Machine states survive human correction. On the first edit of a page, `pipeline/serve.py` writes the raw model output once into `transcription_llm` and appends an entry to that page's `edit_history` carrying the text before the change, the timestamp, and a `source` field that separates human from agent corrections. `transcription` holds the current working text. Because the machine state is preserved, the edits report measures differences against raw output by correction source, excluding pages with open queries and approvals without a recorded reviewer (`pipeline/report_cer_from_edits.py`, report in `reports/cer-from-edits.md`).

There is no single confidence value. The checking tier, the model's own categorical confidence (`result.confidence`, high/medium/low) and the rule-based quality signals remain separate fields in the data. The viewer filters by tier and by signal, not by the self-assessment. Nothing in the pipeline combines them into one number. Categorical rather than numeric confidence was an early project decision, taken because the models do not assess their own output reliably on a numeric scale.

Live counts per tier are in `docs/catalog.json`; the tests pinning the transitions are in `tests/test_trust_tiers.py`.

## Data and rights

The corpus consists of the digitised objects of five collections, with metadata and images in a local backup. Some expected images are missing or damaged. The [scan review](knowledge/tei-working-edition.md) distinguishes a physical image position from a transcribed page. Object and image counts, sizes, languages and hands per collection are in [`knowledge/data.md`](knowledge/data.md); current processing figures come from `docs/catalog.json`.

| Collection | Metadata source |
|---|---|
| Personal documents | [TEI](https://stefanzweig.digital/o:szd.lebensdokumente/TEI_SOURCE) |
| Works (manuscripts) | [TEI](https://stefanzweig.digital/o:szd.werke/TEI_SOURCE) |
| Essay collection | [TEI](https://stefanzweig.digital/o:szd.aufsatzablage/TEI_SOURCE) |
| Correspondence | Backup metadata |
| Letter convolutes (SZ-AAL) | Backup metadata |

The material is predominantly German, with smaller English, French, Italian and Spanish shares according to the TEI metadata. Facsimiles are high-resolution JPEGs served via [GAMS](https://gams.uni-graz.at/) (University of Graz) and do not need to be stored locally.

All transcriptions are published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The facsimiles come from the Literaturarchiv Salzburg (Paris Lodron University of Salzburg) and are not part of this repository. For them the statement in GAMS applies. The exports repeat the statement GAMS gives as owner in its METS of the object, and name none where GAMS names none.

Five letters are in the holdings twice. `o:szd.99001` to `o:szd.99005` are provisional entries with the same images as `o:szd.3020`, `3132`, `3144`, `3155` and `3166`. They count in the total of the catalogue, which marks them as "Dublette".

## Use

### Set up the review tool

The public site is read-only. Run locally, the same viewer becomes the review tool. It needs no API key and no images on your computer, because the facsimiles come from GAMS over the internet. You need [Git](https://git-scm.com/) and [Python](https://www.python.org/downloads/) 3.10 or newer (tested with 3.11). A guide in German for Windows, with troubleshooting, is in [`SETUP-REVIEW.md`](SETUP-REVIEW.md).

```bash
git clone https://github.com/chpollin/szd-htr-ocr-pipeline.git
cd szd-htr-ocr-pipeline
python -m venv .venv
```

Activate the environment, on Windows (PowerShell) with `.venv\Scripts\Activate.ps1`, on macOS and Linux with `source .venv/bin/activate`. If PowerShell refuses to run the script, skip the activation and write `.venv\Scripts\python.exe` in place of `python`, and `.venv\Scripts\python.exe -m pip` in place of `pip`. Repeat this in every new terminal. On macOS and Linux the command before activation may be `python3`.

```bash
pip install -r requirements.txt
python pipeline/serve.py
```

Open <http://localhost:8000>. Above the catalogue stands a line "Arbeitsbereich" (workspace), which the public site does not have. If the port is taken, start with `--port 5501` and open that port. Stop the server with Ctrl+C.

### Correct and approve

Publishing the results makes reviewer names, edit histories, questions and replies public. Keep personal correspondence out of review notes. For early approvals marked `reviewer_recorded: false`, the stored name is a historical default and cannot identify the reviewer.

The interface is in German. The labels are given as they stand on the buttons.

1. Set your name under "Prüfname festlegen". It is stored with every correction and approval. The server only suggests the name from `SZD_REVIEWER` or the Git configuration, and nothing is approved until you have confirmed it once in this browser.
2. Open an object, choose "Bearbeiten" and correct the text page by page against the facsimile. The markup bar inserts the marks, "About" explains them.
3. "Speichern" stores the page in `results/`. Turning the page or leaving the edit mode stores it as well. This is no approval, and the text of the model is kept.
4. "Approve" states that you have compared the whole object with the facsimile. "GT Verify" states that the text is exact to the character and can serve as reference. Both store open changes first. "Freigabe zurücknehmen" withdraws an approval.
5. "Rückfrage" marks a passage of the page for somebody who knows the handwriting.

If somebody else has changed the object in the meantime, the tool refuses to overwrite it and says so. Your text stays in the field and in the browser. To take it over, copy it, choose "Seite zurücksetzen", which shows the new state, and work it in. Text that is not stored yet also survives a reload, and the catalogue lists the objects concerned.

### Publish corrections

Write access to the repository is needed, otherwise work in a fork and open a pull request. The panel under "Arbeitsbereich" offers these commands for copying.

```bash
git commit -m "Correct o_szd.161: pages 1 and 2" results
git pull --rebase
python pipeline/publish.py
git commit -m "Renew viewer data and exports" results docs
git push
```

Run them one by one, stop at an error, and do not correct anything while `publish.py` runs. The first commit saves your corrections. `git pull --rebase` integrates changes from others. The second commit saves the viewer data and exports regenerated by `publish.py`. GitHub Pages publishes `docs/` on every push to `main`.

If `git commit` says "nothing to commit", there is nothing new to store, and you can go on. If `git pull` reports a conflict, two people have changed the same passage. Open the result file, compare both texts between the conflict marks, keep the right one, then run `git add` on the file and `git rebase --continue`. If you are unsure, `git rebase --abort` brings back your committed state, and you can ask the project lead. If one person has approved an object while another corrected it, Git joins both, and `publish.py` marks the object as corrected since the approval. If `git push` is rejected, somebody has pushed in the meantime. Run the block again from `git pull --rebase` on. A conflict in `docs/` or in an export concerns generated files, so take either side and run `publish.py` again.

### Export

```bash
python pipeline/export_page_json.py o_szd.161 -c lebensdokumente
python pipeline/export_mets.py o_szd.161 -c lebensdokumente
python pipeline/export_pagexml.py o_szd.100 -c lebensdokumente   # needs layout data
python pipeline/export_tei.py o_szd.161 -c lebensdokumente
```

With `--all` in place of the object, a script renews every export that no longer matches its result file, and `--dry-run` only lists them. Exports are separate files and keep the older text until then. `python pipeline/publish.py` renews all formats and the viewer data in one go. An object that has no export of a format yet is written only with `--new`, also when you name the object. For the letter convolutes SZ-AAL check the document type first, which the export would give as `manuscript`. Export Page-JSON before TEI, which is built from it. PAGE XML needs the regions of the page in `{id}_layout.json`. Few objects have that file so far. `pipeline/layout_analysis.py` creates it from the image backup with a paid model, see `requirements-layout.txt`.

| Format | Purpose | Written to |
|---|---|---|
| Page-JSON v0.2 | internal working format with descriptive metadata, [schema](schemas/page-json-v0.2.json) | `results/{collection}/{id}_page.json` |
| METS/MODS | archival container for GAMS, Transkribus, eScriptorium and OCR-D, with metadata, links to the scans and to the PAGE XML, without the text itself | `results/{collection}/{id}_mets.xml` |
| PAGE XML 2019 | text and layout per page | `results/{collection}/{id}_page/` |
| TEI | edition in teiCrafter ([`knowledge/teicrafter-integration.md`](knowledge/teicrafter-integration.md)) | `results/{collection}/{id}.tei.xml`, with `--enrich-markers` and the markup as TEI elements in `{id}.enriched.tei.xml` |

### Transcribe

A new transcription needs three things in addition. Copy `.env.example` to `.env` and enter them there.

- `SZD_BACKUP_ROOT`, the folder with the image backup of the SZD facsimiles. It is not public, and access goes through the project.
- `GOOGLE_API_KEY`, a [key of the Gemini API](https://ai.google.dev/). Calls are charged.
- `HTR_MODEL`, the model. There is no default, because the provider has switched off `gemini-3.1-flash-lite-preview`, from which the stored results come. The choice of a successor is open ([`knowledge/plan.md`](knowledge/plan.md)).

```bash
pip install -r requirements-transcription.txt

python pipeline/transcribe.py --all --incomplete --dry-run   # what lacks text, without a call
python pipeline/transcribe.py o_szd.161 -c lebensdokumente    # one object
python pipeline/transcribe.py --all --incomplete              # only what lacks text
```

An object that has a result is skipped, whichever model it came from. `--incomplete` selects the results with unread scans or an unclear assignment of text to scan, `--force` also the complete ones. An object that somebody has corrected, checked or annotated is never transcribed again, and a run that reads fewer pages than the stored result leaves it in place. After the first run with a new model, add its name to `STORED_MODELS` in `pipeline/config.py`, so that other computers find the results. Then rebuild the viewer data.

The scripts are described in [`pipeline/README.md`](pipeline/README.md), the result files in [`results/README.md`](results/README.md).

### Tests

No API key and no image backup are needed.

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium   # for the browser tests, skipped without it
python -m pytest tests/ pipeline/
```

The tests cover the review server and its tiers, two people saving at the same time, the viewer in a real browser (public and with the review server), the transcription run with a simulated model, the exports, and the viewer data against the results. `.github/workflows/tests.yml` runs the same command on every push.

### Review API

`pipeline/serve.py` answers on this computer only. The viewer calls it when it is opened under `localhost` or `127.0.0.1`.

| Endpoint | Function |
|---|---|
| `GET /api/object` | current page texts, review state, queries and `revision` of one object |
| `GET /api/states` | review state of all objects |
| `GET /api/status` | suggested reviewer name |
| `GET /api/git-status` | uncommitted files under `results/` |
| `POST /api/edit` | store corrected texts, sets no tier |
| `POST /api/approve` | set `approved`, `gt_verified` or `agent_verified`, or withdraw an approval |
| `POST /api/consult` | raise or settle a query |

A `POST` needs the header `Content-Type: application/json`. `/api/edit` and `/api/approve` also need `expected_revision`, the `revision` from `/api/object`. If the object has changed since, the server answers 409 and stores nothing. The fields are described at the top of [`pipeline/serve.py`](pipeline/serve.py).

## How this was built

The repository was built with [Promptotyping](https://dhcraft.org/Promptotyping/), an iterative method in which a domain expert directs a coding agent through maintained project knowledge. The project lead defined requirements, evaluated results and took directional decisions without writing the code; from July 2026 the project reviewer at the University of Salzburg also corrected transcriptions and committed changes, partly through the agent. The harness was Claude Code. The Co-Authored-By trailers of the commits name Claude Opus 4.6 for the build phase from March to April 2026, and later Claude models for the work since; commits without a trailer do not record whether an agent was involved (`git log --format='%h %(trailers:key=Co-Authored-By,valueonly)'`). The project knowledge lives in German in [`knowledge/`](knowledge/INDEX.md), and [`CLAUDE.md`](CLAUDE.md) is the agent's entry point.

Checking is layered. Verification runs automated tests, and rule-based quality signals flag objects for review. Agentic review compares each page with its facsimile in a vision agent that records `agent_verified`, and adversarial multi-agent reviews have audited pipeline stages such as the TEI marker conversion. Scholarly validation lies with the project reviewer, who checks transcriptions against the facsimiles; only humans set `approved` and `gt_verified`, and the reviewer's observations stand as `[J]` paragraphs in [`knowledge/review-findings.md`](knowledge/review-findings.md). Commit `6f06c8e` is the state before the knowledge base was aligned with the Promptotyping document templates on 2026-10-28. The episodes in which a verification layer caught or missed an error are recorded in [`knowledge/journal.md`](knowledge/journal.md).

## Limits

- Transcription depends on proprietary models behind a paid API. The model of the stored results is switched off, and the output of such models varies between runs at the configured temperature (`knowledge/transcription-verification.md`, section 4.3). Re-running the pipeline does not reproduce the stored results. The committed result files, including the raw model output, are the record.
- For some objects the text may stand beside the wrong scan, because the model skipped blank pages. The viewer marks these objects "Zuordnung unklar"; see `knowledge/evaluation-results.md` §9.9.
- Human-verified reference text is scarce. Only part of the ground-truth drafts has been reviewed, so error rates rest on a small human-checked base and on agent checks, which are a model checking a model. The reviewers corrected the model output while seeing it, so a character error rate against their text is probably a lower bound. Current tier counts are in `docs/catalog.json`.
- The model's self-assessed confidence does not discriminate reliably, and recurring error types (Kurrent letter confusions, invented words instead of `[?]`, tabular linearisation, repetition loops) are described in `knowledge/transcription-verification.md` §2 and `knowledge/evaluation-results.md` §9.
- Open work, among it rerunning incomplete transcriptions and calibrating the quality signals against ground truth, is tracked in [`knowledge/plan.md`](knowledge/plan.md).

## Licence and citation

- Code (pipeline, viewer, tooling): [MIT](LICENSE).
- Documentation, knowledge documents, and other textual content: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Catalogue files taken over from Stefan Zweig Digital (`data/szd_aufsatzablage_tei.xml`, `data/szd_korrespondenzen_tei.xml`, `data/szd_lebensdokumente_tei.xml`, `data/szd_werke_tei.xml`): [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), as stated in their headers, publisher Literaturarchiv Salzburg. `data/szd_autographen_tei.xml` was generated by this project from the metadata of the delivery and names no licence.
- Transcriptions: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Facsimiles: see [Data and rights](#data-and-rights).

Version 0.1.0 (pre-release, reviewed). See the [changelog](CHANGELOG.md) for the scope of verification and the [release list](https://github.com/chpollin/szd-htr-ocr-pipeline/releases) for publication status.

Citation metadata is in [`CITATION.cff`](CITATION.cff) and [`codemeta.json`](codemeta.json).

## Related projects

- [zbz-ocr-tei](https://github.com/chpollin/zbz-ocr-tei), LLM-OCR pipeline for printed texts
- [coOCR HTR](https://github.com/DigitalHumanitiesCraft/co-ocr-htr), browser-based HTR with expert-in-the-loop
- [teiCrafter](https://github.com/DigitalHumanitiesCraft/teiCrafter), TEI annotation as a downstream pipeline stage (separate repo)

## Contact

Technical implementation: Christopher Pollin, [Digital Humanities Craft OG](https://dhcraft.org/)
