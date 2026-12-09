# Contributions (CONTRIBUTIONS.md)

Built from the git history (`git log --author`) and the files, and confirmed by both members. Overall split of the work: about 50/50. The syllabus asks for contributions tied to files, functions, tests, decisions or dated versions, and for shared work and AI assistance to be marked. "Created with AI" below means the file was produced in a Claude session and is described in `AI_USE.md`; it does not replace the member's duty to explain it.

Team: Yasmin Pipilova, Gulzat Maratova.

## Yasmin Pipilova

| Area | Files and versions | Notes |
|---|---|---|
| Data layer | `data/raw/` (downloads and `SOURCES.md`), `src/ingest.py`, `src/download_rates.py`, `src/download_oil.py`; commits of 2026-10-04 | written with Claude (chat) help, see AI_USE.md |
| Indicator and plan | `docs/indicator_card.md`, `docs/preregistration.md` (first term), `docs/artifact_schema.md`; commits of 2026-10-05 | written together; committed by Yasmin |
| First-term checks | `src/robustness.py`, `src/report_tables.py`, `src/feedback.py`, `src/decision_rule.py` (and their panels), reproducibility tooling (`run.bat`, `src/check.py`, `src/acceptance.py`), `src/figures.py`, `src/style.py`; commits 2026-10-15 to 2026-10-19 | |
| Revision after the defence | `docs/data_cleaning_log.md`, `src/revision_*.py`, `src/build_fx_purchases.py`, `src/scenarios.py`, `src/deposit_calculator.py`, `src/backtest.py`, `src/revision_dashboard.py`; commits 2026-11-10 to 2026-12-01 | decisions recorded in her report of 2026-12-01: 3 IQR rule, no HAC (GLS as check), purchases not cleaned, lag 1 only, rule fixed in advance for model choice |
| Report | `docs/report.docx` | |
| Final week | `prereg/reality_check.md` (frozen 2026-12-09), static website `src/build_site.py` and `docs/` (deposit and dollarization tabs, GitHub Pages); commits of 2026-12-09 | created with Claude (AI_USE.md); reviewed by Yasmin |

## Gulzat Maratova

| Area | Files and versions | Notes |
|---|---|---|
| Model layer (first term) | `src/model.py`, `tests/test_model.py`; commits 2026-10-06 | created with Claude Code (AI_USE.md); reviewed by Gulzat |
| First website and tests | `src/app.py`, `tests/test_app.py`, `tests/test_ingest.py`; commits 2026-10-06 and 2026-10-17 | created with Claude Code |
| Documents and checks | `README.md`, acceptance records in `docs/acceptance_checks.md` (fresh clone, 1 min 23 s), fresh-clone run of 2026-10-18 | |
| Endterm branch `endterm` | `src/update.py`, `src/clean_data.py`, `src/fx_backtest.py`, `src/build_artifact.py`, `src/check_endterm.py`, `src/endterm_app.py`, `tests/test_endterm.py`, `ledger/evidence_ledger.csv`, `docs/decision.json`, `DATA.md`, `prereg/prereg.md`, `docs/model_card.md`, `DECISIONS.md`, `REUSE.md`, `tests/acceptance.md`; commits of 2026-12-01 | created with Claude Code in Gulzat's sessions; reviewed by Gulzat |

## Shared work

- Choice of the topic and of the decision (household primary, bank secondary): agreed together.
- Reading the instructor's feedback (5 and 27 November): Yasmin; incorporation into the endterm: shared.
- Each member should be able to explain every file above, including those written by the other member.

## Evidence

`git log --format='%h %an %ad %s'`, `git log --author=...`, `ledger/evidence_ledger.csv` (number to script to file), `AI_USE.md`.
