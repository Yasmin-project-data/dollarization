# Reuse of earlier work (REUSE.md)

The week-10 brief and the week-11 lecture allow reuse of earlier work if it is declared and if what is new is named. DRAFT written with AI help (AI_USE.md, entry D10); the team must confirm it.

## Reused (first term, Group Assignment 1)

| What | Where | Author per git |
|---|---|---|
| Data pipeline and the five raw series | `src/ingest.py`, `src/download_*.py`, `data/raw/`, `data/processed/` | Yasmin |
| Error-correction model, tests and diagnostics of dollarization | `src/model.py`, `src/robustness.py`, `src/report_tables.py` | Gulzat (model), Yasmin (robustness, tables) |
| Treasury signal and VAR feedback analysis | `src/decision_rule.py`, `src/feedback.py` | Yasmin |
| First website, tests, one-command run, acceptance records | `src/app.py`, `tests/`, `run.bat`, `docs/acceptance_checks.md` | Gulzat and Yasmin |
| Report | `docs/report.docx` | Yasmin, Gulzat |

## Reused (revision after the defence, 2026-11-10 to 2026-12-01)

Outlier cleaning, stationarity and lag tests, final model, households' dollar purchases as a driver and mediator, scenarios, deposit calculator, rolling backtest and dashboard: `docs/data_cleaning_log.md`, `src/revision_*.py`, `src/build_fx_purchases.py`, `src/scenarios.py`, `src/deposit_calculator.py`, `src/backtest.py`, `src/revision_dashboard.py` (Yasmin).

## New for the endterm (branch `endterm`)

| What | Where |
|---|---|
| A different decision-maker and decision: a household choosing a deposit currency, with a 12-month horizon and a regret loss | `docs/decision.json`, `DECISIONS.md` |
| 12-month exchange-rate rolling-origin backtest and regret of deposit choices | `src/fx_backtest.py`, `outputs/fx_backtest_*.csv` |
| One command that rebuilds everything in a safe order; cleaning that can be rebuilt from scratch | `src/update.py`, `src/clean_data.py` |
| One artifact, an evidence ledger and number checks | `src/build_artifact.py`, `src/check_endterm.py`, `ledger/`, `docs/expected_numbers_endterm.json` |
| A website that only reads the artifact (no estimation) | `src/endterm_app.py` |
| Data audit, pre-registration, model card, decisions, declarations | `DATA.md`, `prereg/prereg.md`, `docs/model_card.md`, `DECISIONS.md`, `AI_USE.md`, `CONTRIBUTIONS.md`, `DECLARATION.md` |
| Tests | `tests/test_endterm.py` |
