# Pre-registration: 12-month exchange-rate forecast and the household deposit rule

Status: DRAFT written with AI help (AI_USE.md, entry D03). The team must confirm every choice and rewrite the text in its own words **before** the file is frozen. Once it is committed, the commit hash is its time stamp; after that nothing in this file is edited. Later changes go to DECISIONS.md with the reason.

Written on 2026-12-01. The outcome (the exchange rate of August 2027) does not exist yet.

## 1. Targets and horizon

- **Primary target:** the official National Bank USD/KZT rate on the last working day of **2027-08** (the end-of-month rate; the same series the repository uses).
- **Forecast origin:** 2026-08, the last month with all inputs in the repository. The horizon is therefore **12 months**, the term of the deposit in the decision.
- **Secondary (not frozen here):** the one-month dollarization nowcast behind the bank view. It is evaluated only in the historical backtest.

## 2. Frozen forecasts

Values come from `model/endterm_artifact.json` (rows `forecast_*` of `ledger/evidence_ledger.csv`). Last observed rate at the origin: 464.77.

| Method | Point forecast for 2027-08, KZT per USD | 80% interval |
|---|---|---|
| **naive** (benchmark and headline): the rate stays where it is | 464.77 | 441.5 to 533.0 |
| drift12: the average monthly change of the last 12 months continues | 401.1 | 326.1 to 458.6 |
| drift60: the average monthly change of the last 60 months continues | 473.0 | 392.2 to 505.0 |
| ar1: AR(1) with constant on monthly log changes, last 120 months | 480.3 | 402.3 to 500.0 |

Intervals: the point forecast plus the 10th and 90th percentile of the same method's own past 12-month errors (2016-01 to 2025-08, 116 origins).

Break-even at the origin: with average household deposit rates of 14.6% (tenge) and 0.9% (dollars), the dollar deposit pays more only if the tenge weakens by more than **13.6%** over 12 months.

## 3. Models and windows

As in `src/fx_backtest.py`. Each method is refitted at every origin using only data up to the origin (naive: nothing to fit; drift12: last 12 monthly changes; drift60: last 60; ar1: last 120). Nothing after the origin month is used; the test `tests/test_endterm.py` changes values after a cut-off and requires identical forecasts.

## 4. Evaluation rule (fixed before the outcome)

- **Forecast error:** actual minus forecast of the 12-month log change of the rate. Reported as RMSE and MAE in percentage points and as a ratio to the benchmark.
- **Money loss:** regret of the deposit choice (what a wrong choice cost compared with the better deposit, in percent of the amount), for a household whose goal is in tenge and for one whose goal is in dollars.
- **A challenger beats the benchmark** only if its RMSE at 12 months is lower than the naive RMSE over all origins up to the scoring date **and** the Diebold-Mariano test (Newey-West variance, lag 11) gives p < 0.10. Otherwise the benchmark stays the headline. The same rule applies to the deposit rule: "follow a forecast" must have lower mean regret than "always tenge" at p < 0.10.
- **Intervals** are judged by coverage: the 80% interval is called calibrated if it covers between 70% and 90% of outcomes over at least 30 origins.
- The scoring date for the primary target is the first working day after the August 2027 rate is published.

## 5. What was already known when this was written (disclosure)

The historical backtest (2016-01 to 2025-08) was run **before** this document was written. Its results are inputs, not pre-registered claims: no method beat the naive forecast at 12 months (RMSE ratios 1.29 to 2.53); in the decision backtest "always tenge" had a mean regret of 1.2% of the amount for a tenge-goal household against 6.8% for "always dollars". Only the forecasts in section 2 are pre-registered.

## 6. What would make us drop or change a model

- A challenger is dropped as a headline candidate if its RMSE is above the naive RMSE at two scoring dates in a row.
- The rule "default to the tenge deposit" is re-examined if the break-even depreciation falls below the median past 12-month depreciation (4.1%), because the tenge deposit then no longer has a margin; the page would then show a split.
- The interval method is changed if the 80% interval covers less than 70% or more than 90% of outcomes over at least 30 origins.

## 7. Open item for the Final

The Reality Check needs a value that is published after the freeze and before Week 15 (for example the official USD/KZT rate on a stated December 2026 date). **TEAM TO DO:** choose the series, then add the point forecast, the 80% interval, the benchmark and a fallback in a new file `prereg/reality_check.md` committed before the release.
