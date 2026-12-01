# Contributions (CONTRIBUTIONS.md)

DRAFT built from the git history (`git log --author`) and the files. **Each member must read their own section, correct it, and sign `DECLARATION.md`.** The syllabus asks for contributions tied to files, functions, tests, decisions or dated versions, and for shared work and AI assistance to be marked. "Created with AI" below means the file was produced in a Claude session and is described in `AI_USE.md`; it does not replace the member's duty to explain it.

Team: Yasmin Pipilova, Gulzat Maratova.

## Yasmin Pipilova

| Area | Files and versions | Notes |
|---|---|---|
| Data layer | `data/raw/` (downloads and `SOURCES.md`), `src/ingest.py`, `src/download_rates.py`, `src/download_oil.py`; commits of 2026-10-04 | AI use: **TO COMPLETE (Yasmin)** |
| Indicator and plan | `docs/indicator_card.md`, `docs/preregistration.md` (first term), `docs/artifact_schema.md`; commits of 2026-10-05 | the report credits the pre-registration to Gulzat while git shows Yasmin as the committer: **TO CONFIRM together** who wrote it |
| First-term checks | `src/robustness.py`, `src/report_tables.py`, `src/feedback.py`, `src/decision_rule.py` (and their panels), reproducibility tooling (`run.bat`, `src/check.py`, `src/acceptance.py`), `src/figures.py`, `src/style.py`; commits 2026-10-15 to 2026-10-19 | |
| Revision after the defence | `docs/data_cleaning_log.md`, `src/revision_*.py`, `src/build_fx_purchases.py`, `src/scenarios.py`, `src/deposit_calculator.py`, `src/backtest.py`, `src/revision_dashboard.py`; commits 2026-11-10 to 2026-12-01 | decisions recorded in her report of 2026-12-01: 3 IQR rule, no HAC (GLS as check), purchases not cleaned, lag 1 only, rule fixed in advance for model choice |
| Report | `docs/report.docx` | |

## Gulzat Maratova

| Area | Files and versions | Notes |
|---|---|---|
| Model layer (first term) | `src/model.py`, `tests/test_model.py`; commits 2026-10-06 | created with Claude Code (AI_USE.md): **TO COMPLETE (Gulzat)** |
| First website and tests | `src/app.py`, `tests/test_app.py`, `tests/test_ingest.py`; commits 2026-10-06 and 2026-10-17 | created with Claude Code |
| Documents and checks | `README.md`, acceptance records in `docs/acceptance_checks.md` (fresh clone, 1 min 23 s), fresh-clone run of 2026-10-18 | |
| Endterm branch `endterm` | `src/update.py`, `src/clean_data.py`, `src/fx_backtest.py`, `src/build_artifact.py`, `src/check_endterm.py`, `src/endterm_app.py`, `tests/test_endterm.py`, `ledger/evidence_ledger.csv`, `docs/decision.json`, `DATA.md`, `prereg/prereg.md`, `docs/model_card.md`, `DECISIONS.md`, `REUSE.md`, `tests/acceptance.md`; commits of 2026-12-01 to 2026-12-02 | created with Claude Code in Gulzat's sessions; **TO COMPLETE (Gulzat):** which parts you reviewed, changed and can explain |

## Shared work

- Choice of the topic and of the decision (household primary, bank secondary): **TO COMPLETE**: who proposed it, and when it was agreed.
- Reading the instructor's feedback (5 and 27 November): Yasmin; incorporation into the endterm: shared.
- Each member should be able to explain every file above, including those written by the other member.

## Evidence

`git log --format='%h %an %ad %s'`, `git log --author=...`, `ledger/evidence_ledger.csv` (number to script to file), `AI_USE.md`.
