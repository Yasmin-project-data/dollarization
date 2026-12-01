# Acceptance checks for the endterm (tests/acceptance.md)

How each check is run and what passes. Automated checks are in `tests/test_endterm.py` (`python -m pytest tests/test_endterm.py`); the others are done by hand. Fill the **Result** column only after running the check, with the date and who ran it. Do not write "pass" for a check that was not run.

| # | Check | How | Passes when | Result |
|---|---|---|---|---|
| 1 | Clean clone installs without repair | `git clone`, `python -m venv .venv`, `pip install -r requirements.txt` | no manual fix needed | see below |
| 2 | One command rebuilds every number | `python src/update.py` | exit code 0, all stages and checks pass | see below |
| 3 | Deleting `data/processed/` is repaired | delete the folder, run `python src/update.py` | all files come back; the checks pass | see below |
| 4 | The site starts with one command and renders quickly | `streamlit run src/endterm_app.py`; headless time in `test_app_renders_and_shows_artifact_numbers` | the front page shows without error, headline visible without scrolling | see below |
| 5 | The headline numbers are read from the artifact | `test_app_does_not_estimate_anything`, `test_app_renders_and_shows_artifact_numbers` | no estimation code in the app; the shown break-even equals the artifact | see below |
| 6 | Every number has a ledger row | `test_every_number_has_a_ledger_row` | each id has source, script, file, where used | see below |
| 7 | No leakage after the cut-off | `test_forecast_ignores_values_after_cutoff`, `test_backtest_rows_do_not_depend_on_later_data` | changing values after the cut-off changes no forecast, no interval | see below |
| 8 | The calculator is coherent | `test_calculator_default_matches_the_artifact_breakeven`, `test_calculator_responds_to_the_scenario` | break-even equals the formula; the result changes with the scenario | see below |
| 9 | A missing artifact gives a plain message | rename `model/endterm_artifact.json`, reload; `test_missing_artifact_gives_a_plain_message` | a message with the repair command; no stack trace | see below |
| 10 | The site works offline | switch the network off, reload | the page loads from local files | **TO RUN by hand** |
| 11 | No credentials or personal data in the files or the history | search the working tree and `git log -p` for keys, tokens, passwords | nothing found | **TO RUN by hand** |
| 12 | The numbers reproduce within tolerance | `python src/check_endterm.py`, `python src/check.py` | all numbers within the tolerance (headline +-0.01 pp) | see below |

For the Final (not required for the endterm): readable at 360 px width, colour-blind-safe palette (the palette is Okabe-Ito), alt text for charts (a text description sits under each chart), page under 3 seconds, data downloads, Methods and limits page, "Run it yourself" text, public URL.
