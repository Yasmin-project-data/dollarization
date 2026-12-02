# Model card

DRAFT written with AI help (AI_USE.md, entry D04). The team must check each statement against the files named in it and rewrite it in its own words. Numbers are the ones in `model/endterm_artifact.json`; their provenance is in `ledger/evidence_ledger.csv`.

## 1. Models in the product

| | Exchange-rate forecast (household view) | Dollarization nowcast (bank view) |
|---|---|---|
| Question | Where will USD/KZT be in 12 months, and is a dollar deposit worth the risk? | By how much will dollarization change next month? |
| Models | naive, 12-month drift, 60-month drift, AR(1) (`src/fx_backtest.py`) | Error-correction model of the monthly change with households' net dollar purchases of the previous month (`src/revision_*.py`, `src/backtest.py`) |
| Test | rolling origin 2016-01 to 2025-08, 116 origins, refitted each month | rolling origin 2019-01 to 2026-08, 92 months |
| Benchmark | naive (no change) | naive (no change) and seasonal naive |
| Result | no method beats the naive forecast: RMSE ratios 1.29 to 2.53; naive 80% interval covered 79% of outcomes | error 0.82 times the naive error, **not significant** (Diebold-Mariano p = 0.14); 80% interval covered 79% |

## 2. Intended use and users

- **Household view:** a household with savings that chooses between a tenge and a dollar deposit. The page shows the break-even depreciation, how often the tenge deposit won in the past, and what a wrong choice cost. It is an educational tool and **not investment advice**.
- **Bank view:** the treasury of a bank, as a secondary signal for foreign-currency liquidity.
- **Not for:** forecasting the tenge better than "no change"; predicting what a specific bank will offer; choosing a dollar or tenge deposit without considering the household's own goals.

## 3. Data

Six series from the National Bank of Kazakhstan, the Bureau of National Statistics and FRED; see `DATA.md`. Deposit rates are averages over all household deposits, not a bank's offer. The data end in 2026-08 for deposits and rates.

## 4. What the evidence says

- In 116 twelve-month windows opened 2016-01 to 2025-08 the tenge deposit paid more than the dollar deposit in 69%.
- For a tenge-goal household "always tenge" lost on average 1.2% of the amount against the better deposit and "always dollars" 6.8%; the worst single window cost 11.4% and 27.2%.
- None of the forecast-following rules had lower regret than "always tenge".

## 5. One past failure (named for the pre-registration)

**2022-2023.** Every 12-month exchange-rate method that tries to predict a change (drift12, drift60, AR(1)) had a larger error than the naive forecast in those two years (RMSE ratios 1.56 to 2.29): after the early-2022 tenge shock the recent average change was a bad guide to the next year. In the same two years the tenge deposit won 96% of the windows, so a rule that followed such forecasts would have pushed households toward dollars when tenge deposits did better.

**2025 (bank view).** The dollarization nowcast was worse than the naive forecast (RMSE ratio 1.57) although it was better in most other years.

## 6. Limits

- Overlapping 12-month windows: about ten independent years, not 116 observations.
- Estimates are associations over 2016-2026 under a floating tenge, not causal effects. Residual tests of the final dollarization model fail at 5% (Ljung-Box on 4 lags p = 0.019 and Jarque-Bera p = 0.0002; Ljung-Box on 12 lags, p = 0.057, passes narrowly); the tests and the reasons we keep the model are in `docs/data_cleaning_log.md` and on the website.
- No spreads, taxes or deposit-insurance limits.
- Results depend on the 2016-2026 regime; they should not be used for a fixed exchange rate.
