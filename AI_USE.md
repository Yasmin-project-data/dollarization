# AI use declaration (AI_USE.md)

Course rules: AI is allowed and must be disclosed. Quizzes and the individual defence are done without AI. Analysis and report text may use AI if disclosed. Code may use AI if disclosed and each member can explain it.

## Summary

We used AI tools in this project for three things:

1. **Writing and debugging code**: the data pipeline, the cleaning script, the backtests, the tests, the website and the figures.
2. **Helping to interpret results**: explaining test outputs (unit roots, residual tests, Diebold-Mariano, mediation) and checking that numbers agree with the output files.
3. **Drafting documents and parts of the report text**, which we then checked and rewrote in our own words.

**The decisions were made by us.** We chose the question and the decision-maker (a household choosing a tenge or dollar deposit, with the treasury as a second user), the cleaning rule, the model and its variables, the validation and test periods, how to treat the residual problems, and what to report as limitations. The decisions and their reasons are in `DECISIONS.md`. We checked the numbers against the output files, and we can explain every step of the analysis.

## Tools

| Tool | Who used it | Dates |
|---|---|---|
| Claude Code (desktop app, Anthropic) | Gulzat | first term 2026-10-06 to 2026-10-22; endterm 2026-12-01 to 2026-12-03 |
| Claude (chat, Anthropic) | Yasmin | revision work 2026-11-10 to 2026-12-01 |

## Where AI was used

| Area | Files | What the AI did |
|---|---|---|
| Code, first term | `src/model.py`, `src/app.py`, first-term tests, README | wrote and debugged the model layer, the first website and the tests |
| Code, revision | `src/revision_*.py`, `src/scenarios.py`, `src/deposit_calculator.py`, `src/backtest.py`, `src/build_fx_purchases.py` | written in Yasmin's sessions: outlier cleaning, tests and lag choice, mediation, autocorrelation, scenarios, calculator, backtest |
| Code, endterm | `src/clean_data.py`, `src/update.py`, `src/build_artifact.py`, `src/check_endterm.py`, `src/fx_backtest.py`, `src/endterm_app.py`, `tests/test_endterm.py` | wrote the one-command pipeline, the artifact and ledger, the exchange-rate backtest, the website and the tests |
| Code, figures | `src/regression_table.py`, `src/scenarios_figure.py`, `src/report_figures_extra.py`, `outputs/figures/` | wrote the scripts that make the regression table and the report figures from the result files |
| Interpretation | chat sessions | explained test outputs and checked numbers against `outputs/*.csv` and `model/endterm_artifact.json` |
| Documents | `DATA.md`, `prereg/prereg.md`, `docs/model_card.md`, `DECISIONS.md`, `REUSE.md`, `CONTRIBUTIONS.md`, `DECLARATION.md`, `tests/acceptance.md`, `docs/decision.json` | wrote first drafts from existing files; we check and rewrite them |
| Report | `docs/endterm_report.docx`, `docs/report_limitations_conclusion.md` | wrote a draft; the submitted report is rewritten by the team |

## How we checked the AI work

- The pipeline was run from raw data to the website, and the checks reproduce the 42 numbers in `ledger/evidence_ledger.csv`.
- Tests (`python -m pytest`) cover cleaning, absence of data leakage, the break-even formula, the Diebold-Mariano test, the ledger and the website.
- Coefficients and p-values of the regression table agree with `outputs/chosen_model_ols_vs_gls.csv`.
- The address of the National Bank page was opened and the download date (2026-11-27) is written in `data/raw/SOURCES.md`.

## Limits of what we checked

The survey of the Association of Financiers of Kazakhstan was read only in news reports, not in the original publication, and it is not used in any number of the project.

Where AI wrote a first draft (documents, report text), each member must read it, check every number and rewrite it in her own words before signing `DECLARATION.md`.
