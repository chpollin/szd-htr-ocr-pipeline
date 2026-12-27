# Changelog

## 0.1.0 (pre-release, reviewed)

This first numbered version includes the catalogue and facsimile viewer, the local tool for correcting and approving transcriptions, the transcription pipeline and exports to Page-JSON v0.2, METS/MODS, PAGE XML and TEI. Formats and addresses may change before 1.0.

### Verification

Independent agent review covered the software, catalogue and correction report. The automated tests cover saving and conflicting edits, review status, browser interaction, exports and consistency between results and the public viewer. The transcription tests simulate model responses. The private TEI evidence suite runs separately where the reference files are available.

Both character error reports exclude early approvals without a recorded reviewer. The [correction report](reports/cer-from-edits.md) groups edited pages by source. For the share with a recorded human review status, count objects in [the catalogue](docs/catalog.json) with `reviewStatus` equal to `approved` or `gt_verified`, excluding entries with `reviewerRecorded` set to false, and divide by all catalogue objects. Until 24 December 2026, saving a correction also approved the entire object. The records cannot establish how many of those approvals followed a full check.

### Limits

No domain expert has accepted this version. Most transcriptions still need checking against the facsimiles. Some scans remain unread or have uncertain text assignments. Earlier texts may predate the current editorial rules. A fluent rewrite can escape the quality checks, as documented in [issue 3](https://github.com/chpollin/szd-htr-ocr-pipeline/issues/3). Exports omit the SZ-AAL letter bundles and duplicate records 99001–99005. A trial import of METS into GAMS remains open.
