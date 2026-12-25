<!-- template: Vorlage Action-Layer v0.5, https://dhcraft.org/Promptotyping/promptotyping-document/action-layer -->

# Project instructions for SZD OCR/HTR Pipeline

VLM-based HTR/OCR pipeline for the Stefan Zweig estate at the Literaturarchiv Salzburg, an experimental sub-project of [Stefan Zweig Digital](https://stefanzweig.digital/). The method is Promptotyping. The documents in `knowledge/` hold the domain knowledge, specification and architecture from which the code is implemented. The project lead decides on the substance and does not write the code. The project reviewer (University of Salzburg) checks the results against the material. Roles and model involvement are in `knowledge/project.md`.

- GitHub: https://github.com/chpollin/szd-htr-ocr-pipeline
- Python 3.10+ (tested with 3.11)
- Licence: see `README.md`, section Licence and citation

## Knowledge base

The knowledge base lives in `knowledge/` and is written in German, a project decision recorded in `knowledge/INDEX.md`. At every session start, after this file, read `knowledge/INDEX.md`, then the beginning of `knowledge/journal.md` (`## Open`) and `knowledge/plan.md`, then the document relevant to the task. Consult `knowledge/journal.md` when the origin or reason of a transition is needed.

| Task | Read first |
|---|---|
| Project frame, roles, licence | `knowledge/project.md` |
| Source data, collections, backup, languages | `knowledge/data.md` |
| Requirements, review model, result JSON, output formats, decision log | `knowledge/specification.md` |
| Data flow, prompt system, components, environment variables, METS/MODS/PAGE XML, security | `knowledge/architecture.md` |
| Page-JSON format | `knowledge/page-json-architecture.md` |
| Layout analysis | `knowledge/layout-analysis-architecture.md` |
| Transcription rules and markup | `knowledge/transcription-guidelines.md` |
| Quality signals and verification procedures | `knowledge/transcription-verification.md` |
| Error types, CER against human-checked text, known model limits | `knowledge/evaluation-results.md` |
| TEI working edition, scan coverage, offline TEI export | `knowledge/tei-working-edition.md` |
| Status, approval, authority | `knowledge/governance.md` |
| Accepted work and open decisions | `knowledge/plan.md` |
| Open input or handover | `knowledge/journal.md`, section `## Open` |
| Origin or reason of a decision unclear | `knowledge/journal.md` |

## Working rules

- Open points. Read `## Open` at the top of `knowledge/journal.md` at every session start. Check source and current target of each point you use, integrate durable content first, write the journal record, then remove the point from `## Open`.
- Journal. Write one entry per coherent transition at the top of `knowledge/journal.md`, newest first, with the fields of the journal template (Anlass, Befund, Entschieden, Korrigiert, Geändert, Belege) and at least one commit or other evidence. Past entries change only in a compaction that follows the template and records its parent commit.
- Authority. Only humans set `approved` and `gt_verified`, through Approve and GT Verify. A correction stores text and never sets a tier. Paragraphs marked **[J]** (observations of the project reviewer) are never reworded. The full rules are in `knowledge/governance.md`.
- Invent nothing. Figures come from code, result data or `reports/`, transcription rules from `knowledge/transcription-guidelines.md`. Ask when knowledge is missing.
- Truth hierarchy. Code and result data precede `knowledge/`, `knowledge/` precedes `reports/`. Report contradictions instead of letting them diverge silently.
- No volatile figures in this file or in knowledge documents. Current figures come from `python pipeline/transcribe.py --all --dry-run` and `docs/catalog.json`. Future work belongs in `knowledge/plan.md`, dated measurement and audit reports in `reports/`.
- After changing `README.md`, rebuild the project page with `build_about()` (see Commands), because the viewer renders it. `knowledge/` is linked on GitHub and never built into `docs/`.

## Design principles

The viewer follows the SZD design system in `docs/app.css`. There is no separate `design.md`. Binding:

- Keep the checking status visible per object and never condense it into a global score.
- Show editing controls only in local operation.
- Output every interpolated string through `escapeHtml()`. No runtime CDNs, libraries are vendored under `docs/lib/`.

## Scope

What this project does not do:

- critical edition or prosopographical indexing (`knowledge/project.md`, Abgrenzungen)
- reproducible recomputation of the model outputs (`knowledge/architecture.md`, Abhängigkeitsgrenze)

What you must not do:

- rewrite past journal entries outside a template compaction, or reword **[J]** paragraphs

## Known limits

The recurring model errors (Kurrent confusions, invented words instead of `[?]`, repetition loops, tabular linearisation, false duplicate-page signals on colour-chart double shots) are described in `knowledge/transcription-verification.md` §2, `knowledge/evaluation-results.md` §9 and in `reports/pipeline-totalausfaelle.md`. Treat gaps listed there as known limits rather than new bugs.

## Tools

Before dependent steps, check the available tools, runtimes and connections. A missing binding rule source holds the dependent change. Name checks you did not run. A received document or available tool does not widen the task.

### Commands

```bash
# Setup for reviewing, viewing and exporting
pip install -r requirements.txt

# Transcription (needs requirements-transcription.txt, and in .env GOOGLE_API_KEY, HTR_MODEL and SZD_BACKUP_ROOT;
# paid API calls, only with the approval of the project lead)
python pipeline/transcribe.py o_szd.161 -c lebensdokumente     # single object
python pipeline/transcribe.py -c werke                          # collection
python pipeline/transcribe.py --all --dry-run                   # list without API calls
python pipeline/transcribe.py --all --incomplete --dry-run      # what lacks text
# Existing results are skipped without --incomplete or --force, human work always.
# Further options: --group, --limit N, --max-images N, --chunk-size N, --delay 2.0

# Local dev server with review API
python pipeline/serve.py [--port 5501] [--rebuild]

# Everything derived from results/ (viewer data and stale exports), after every change there and before the commit
python pipeline/publish.py

# Viewer data
python pipeline/build_viewer_data.py                                                   # everything
cd pipeline && python -c "from build_viewer_data import build_about; build_about()"  # about.json only

# Exports (--all renews what no longer matches results/; --new also writes missing ones, check the rights first)
python pipeline/export_page_json.py --all [--dry-run]           # Page-JSON v0.2, needed before TEI
python pipeline/export_mets.py --all [--dry-run]                # METS/MODS
python pipeline/export_pagexml.py --all [--dry-run]             # PAGE XML
python pipeline/export_tei.py --all [--dry-run]                 # TEI
```

Tests run without an API key or local image backup and are mandatory before every commit:

```bash
pip install -r requirements-dev.txt
python -m pytest tests/ pipeline/
```

`tests/` checks the save path and trust-tier transitions of `serve.py`, the transcription run with a simulated model, the exports against `results/` and the schema, the viewer data against the results and, where Playwright with Chromium is installed (required in CI), the viewer in a browser, public and with the review server. A change under `results/` therefore needs rebuilt viewer data and exports before the tests pass. `pipeline/test_*.py` are older regression tests that also run standalone. `.github/workflows/tests.yml` runs the same command on every push.

### Conventions

- Renamed knowledge documents keep their former file name under `aliases:`.

### Security

- Never read or print `.env`. Secrets live only in environment variables. `.env` is gitignored and has never been in the Git history.
