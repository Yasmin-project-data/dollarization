# AI use declaration (AI_USE.md)

Course rules: AI is allowed and must be disclosed (syllabus section 9, brief section 9). Quizzes and the individual defence are RED: no AI. Analysis and report text are YELLOW (disclose); implementation is GREEN (disclose, and each member must be able to explain every line they ship).

**How to read this file.** The "Student action" and "Verification by the student" columns marked **TO COMPLETE** can only be filled in by the team member named in the entry, in their own words: what they accepted, rewrote or rejected, and what they checked themselves. Nothing in those columns has been guessed. Where verbatim prompts exist they are quoted; where they were not saved, that is said plainly.

## Tools

| Tool | Model shown in the session | Who used it | Dates |
|---|---|---|---|
| Claude Code (desktop app, Anthropic) | Claude Sonnet 5.5 | Gulzat | first term: 2026-10-06 to 2026-10-22; endterm: 2026-12-01 |
| Claude (chat) | not exposed | Yasmin | revision work 2026-11-10 to 2026-12-01: **TO COMPLETE (Yasmin)**: tool, version, dates |

Web search by the assistant was used to find the Association of Financiers of Kazakhstan survey and published references (results quoted in the chat; no text was copied into the repository).

## Entries for the endterm (Gulzat, Claude Code, 2026-12-01)

Prompts (verbatim, from the chat that Gulzat keeps; the full export is available on request):

- P1: "Завтра у нас сабмишн. Как нам и что нам сделать что бы сдать на фуллку. ... Дай clear vision что нам найти что сделать типа мы и ты вместе будем делать."
- P2: "короче все что в твоих руках сделай можешь пушать пох если че удалим и когда моя очередь будет остановись и задачи мне давай (найти инфу ау мау) всее что в твоих руках сделай"
- P3 (on documents): "И я думаю лучше попросим его нам написать, потом сами чисто своими словами напишем."

| ID | Material (exact location) | What the AI did | Student action | Verification by the student |
|---|---|---|---|---|
| D01 | `docs/decision.json` (commit 92030f4), the decision text on the website | drafted the decision, rule and loss wording | **TO COMPLETE (Gulzat/Yasmin)**: choices of decision-maker, date, threshold are the team's | **TO COMPLETE** |
| D02 | `DATA.md`, addition to `data/raw/SOURCES.md` | drafted the source table, gaps and notes from existing files | **TO COMPLETE**: fill the items marked TO CONFIRM | **TO COMPLETE** |
| D03 | `prereg/prereg.md` | drafted the pre-registration; numbers copied from `model/endterm_artifact.json` | **TO COMPLETE**: confirm every rule before the freeze commit | **TO COMPLETE** |
| D04 | `docs/model_card.md` | drafted the model card and the named past failure | **TO COMPLETE** | **TO COMPLETE**: compare each number with the ledger |
| D05 | `src/clean_data.py` (commit 23e915f) | merged the cleaning rule (Yasmin's, commit 7fd5a47, and a later addition in `src/revision_m2.py`) into one script | **TO COMPLETE** | assistant ran the script: outlier log identical byte for byte; cleaned table equal to the committed one within floating-point rounding; test `test_cleaning_rebuilds_the_committed_file` |
| D06 | `src/update.py`, `src/build_artifact.py`, `src/check_endterm.py`, `ledger/evidence_ledger.csv` | wrote the one-command pipeline, the artifact builder and the checks | **TO COMPLETE** | assistant ran the full pipeline (20 stages) and the checks; tests in `tests/test_endterm.py` |
| D07 | `src/fx_backtest.py`, `outputs/fx_backtest_*.csv` | wrote the 12-month exchange-rate rolling-origin backtest and the regret tables | **TO COMPLETE** | tests: no leakage after the cut-off, backtest rows independent of later data, Diebold-Mariano detects a better method |
| D08 | `src/endterm_app.py` | wrote the read-only website | **TO COMPLETE** | tests: renders, shows artifact numbers, calculator equals the break-even formula, does not estimate anything, plain message when the artifact is missing |
| D09 | `tests/test_endterm.py` | wrote the tests | **TO COMPLETE** | assistant ran `python -m pytest`: all tests pass at the time of writing |
| D10 | `DECISIONS.md`, `REUSE.md`, `CONTRIBUTIONS.md`, `DECLARATION.md`, `tests/acceptance.md`, README addition | drafted the documents | **TO COMPLETE**: rewrite in your own words | **TO COMPLETE** |
| D11 | `docs/endterm_report.docx`, `docs/report_src/make_endterm_report.py`, `outputs/figures/endterm_*.png` | wrote the report text and the script that builds the document and its four charts from `model/endterm_artifact.json` | **TO COMPLETE**: rewrite the report in your own words, check every statement | assistant: the document passes the Word-format validator; numbers are read from the artifact and result files, not typed (a few measured values in the acceptance table are typed from `tests/acceptance.md`); **TO COMPLETE** by the members |
| D12 | `src/build_artifact.py`, `src/endterm_app.py`, `DATA.md`, `data/raw/SOURCES.md`, `DECISIONS.md` (C15), `docs/model_card.md` | on the team's answers of 2026-12-02 (final model = purchases not cleaned; NBK page address; download date 2026-11-27) aligned the artifact and the site with the final model, wrote the address and date into the source notes | **TO COMPLETE** | assistant opened the NBK address (HTTP 200, page title matches) and re-ran the checks: 42 numbers reproduce; **TO COMPLETE** by the members |

Claims and references checked against original sources: the Association of Financiers' survey figures were read from news reports (Zakon.kz, NUR.KZ, bes.media), **not** from the Association's own publication; they are not used in any number on the website. **TO COMPLETE:** open the primary source before using them.

## Entries for the first term (Gulzat, Claude Code, 2026-10-06 to 2026-10-22)

The model layer (`src/model.py`, unit-root tests, error-correction model, bounds test, diagnostics, hold-out evaluation, artifact), the first website (`src/app.py`), the tests and the README were written with Claude Code in the same tool, from prompts that began with "Братан вообще прочитай репо полностью и изучи его..." (2026-10-06). The use of AI for this work is described in `docs/report.docx`, appendix E (the commits of that period carry no co-author trailer). **TO COMPLETE (Gulzat):** per-file entries as in the table above.

## Entries for the revision (Yasmin)

The scripts `src/revision_*.py`, `src/build_fx_purchases.py`, `src/scenarios.py`, `src/deposit_calculator.py`, `src/backtest.py`, `src/revision_dashboard.py` and `docs/data_cleaning_log.md` (commits of 2026-11-10 to 2026-12-01) were written in Yasmin's sessions. Her report of 2026-12-01 states that verbatim prompts were not saved and that the topics were: outlier cleaning, tests and lag choice, mediation, autocorrelation without HAC, scenarios, deposit calculator, backtest, dashboard. **TO COMPLETE (Yasmin):** per-file entries (tool, dates, what you accepted or rewrote, how you checked). If prompts are unavailable, say so; do not reconstruct them.
