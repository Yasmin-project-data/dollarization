# Data cleaning log (revision after defence)

Data source: data/processed/monthly.csv (built by src/ingest.py). Raw files unchanged.
Model sample: 2016-01 onwards.

## Data issues
| Series | Month | Issue | Decision |
|---|---|---|---|
| usd_kzt_vol | 2023-08 | NBK API has only 4 daily rates (gap 28 Jul - 21 Aug) | Set to missing; used only in robustness L1 |
| usd_kzt_avg | 2023-08 | Same gap | Keep official NBK monthly average 451.94 (manual_values.csv) |
| brent_usd | 2026-08 | Not yet published by FRED at download | No effect: model uses Brent lagged one month |
| brent_usd | 2026-03, 2026-06 | Large jumps | Verified against FRED: [write result] |

## Outliers (replaced by linear interpolation)
Rule: monthly change beyond Q1 - 3*IQR or Q3 + 3*IQR (Tukey far-out), model sample 2016-01 onwards.
FX rate and Brent: change measured in logs. Same rule for all six model variables.
Original data kept in monthly.csv; cleaned data in data/processed/monthly_clean.csv; full list in outputs/outlier_log.csv.

| Series | Month | Old value | Monthly change | Reason |
|---|---|---|---|---|
| dollarization_pct | 2020-03 | 47.437 | +5.046 | COVID / tenge shock (revaluation) |
| dollarization_const_pct | 2019-06 | 44.854 | +2.864 | Extreme monthly jump |
| usd_kzt_avg | 2020-03 | 415.301 | +9.5% | COVID / oil shock |
| usd_kzt_avg | 2022-03 | 499.749 | +13.7% | Early-2022 tenge shock |
| usd_kzt_avg | 2022-04 | 453.384 | -9.7% | Reversal after shock |
| rate_spread | 2016-02 | 8.200 | +2.8 | Rate jump after 2015 float |
| inflation_yoy_pct | 2016-10 | 11.297 | -5.089 | Base effect after 2015 price spike |
| inflation_yoy_pct | 2016-11 | 8.614 | -2.683 | Base effect after 2015 price spike |
| inflation_yoy_pct | 2022-03 | 12.080 | +3.350 | Early-2022 price shock |
| inflation_yoy_pct | 2023-03 | 18.150 | -3.279 | Base effect after 2022 price spike |
| brent_usd | 2020-03 | 33.947 | -49.5% | COVID oil price crash |

Sensitivity: a 2*IQR threshold was considered but not used as the main rule (no standard justification).
Robustness: model will be estimated on both original and cleaned data, results compared.

## Stationarity (cleaned data, 2016-01 onwards)
Tests: ADF (H0 unit root), KPSS (H0 stationary), Zivot-Andrews (H0 unit root, one break).
Full results: outputs/stationarity_tests.csv, outputs/stationarity_extra.csv.

| Variable | Order | Note |
|---|---|---|
| depreciation_1m_pct | I(0) | All tests agree |
| rate_spread | I(1) | Level non-stationary, difference stationary |
| log_brent | I(1) | Level non-stationary (trend-stationary at 5%), difference stationary |
| inflation_yoy_pct | I(1) | Difference stationary once a break (2023-02) is allowed |
| dollarization_pct | I(0)/I(1) | ADF and ZA (break 2017-10) reject unit root, KPSS rejects stationarity |
| dollarization_const_pct | I(0)/I(1) | Difference stationary by all three tests |

No variable is I(2), so the ARDL bounds test is valid. Logit transform checked and gives the same picture, so percentages are kept.

## ACF / PACF (stationary forms, cleaned data, 2016-01 onwards)
Band: +/-1.96/sqrt(n) = +/-0.17. Full results: outputs/acf_pacf_lags.csv.

| Series | Significant PACF lags | Reading | Lag range |
|---|---|---|---|
| d_dollarization | 1 (weak), 10 (isolated) | Short memory | 1-3 |
| depreciation_1m | 1, 2 (negative), 16 (isolated) | Overshoot and partial reversal | 0-3 |
| d_rate_spread | 20 (isolated) | No memory, close to white noise | 0-3 |
| d_inflation_yoy | 1 (strong), 13 | AR(1); lag 12-13 is a base effect of the year-on-year measure | 0-3 |
| d_log_brent | 1, 3 | Short memory | 0-3 |

No structure beyond lag 3 except isolated spikes (about 1 in 24 is expected by chance at 5%).
Maximum lag 3 is kept. Change from the original design: regressor lags now start at 0 (spread shows no memory).
Grid: dependent 1-3, regressors 0-3 = 768 specifications.

## Lag selection (AIC and BIC)
Grid: dependent lags 1-3, regressor lags 0-3, 768 specifications (outputs/lag_selection_grid.csv).
Common sample for all specifications: 2016-05 to 2024-06, n = 98. Hold-out (2024-07 onwards) excluded.
Regressors: depreciation_1m, rate_spread, inflation_yoy, log_brent_lag1.

Result: AIC and BIC both select ARDL(1,0,0,0,0): AIC 273.89, BIC 289.40.
Several models are within 2 AIC points (e.g. Brent with 2 lags: 274.42), so the simplest one is kept;
BIC prefers it clearly (next best +3.8, Brent with 2 lags +5.7).
Consistent with ACF/PACF: only lag 1 of d_dollarization is significant.
Original model (3,1,1,2,2) needed more lags mainly to fit shock-and-reversal patterns that cleaning removed.

## Model estimation: ARDL(1,0,0,0,0), error-correction form
Sample 2016-02 to 2024-06, n = 101. Full results: outputs/revision_diagnostics.csv, outputs/revision_coefficients.csv.

Diagnostics: Breusch-Godfrey(4) p = 0.576, Ljung-Box(12) p = 0.739, Breusch-Pagan p = 0.076,
Jarque-Bera p < 0.001, CUSUM p = 0.987. Residual ACF: no significant lags.
Standard errors: plain OLS (no heteroskedasticity at 5%; original model had BP p < 0.001 and needed HAC).
HAC (4 lags) reported as a check: same variables significant.
Non-normal residuals (fat tails from a few months: mid-2019, late 2021, early 2022); acceptable with n = 101.

Coefficients: depreciation 0.227 (p < 0.001), alpha -0.032 (p = 0.005, half-life 21 months);
spread, inflation, Brent not significant.
Bounds test (PSS 2001, case III, k = 4): F = 9.28 > I(1) bound at 1% (5.06) -> level relationship;
t = -2.87, inconclusive at 5%. Moderate-to-strong evidence of a long-run relationship.
Long-run effect of depreciation: 7.07 (t = 2.41).

## New variable: households' net USD purchases (pre-specified before running)
Source: NBK exchange office statistics, 2016-01 to 2026-10 (data/processed/fx_purchases.csv).
Variable: net USD purchases as % of total deposits of the previous month; cleaned with the same 3*IQR rule.
Idea (instructor feedback): insignificant drivers may act through a third variable.
Part A, explanation: X (depreciation, spread, inflation, Brent) -> USD purchases -> dollarization;
indirect effect = a*b, 95% bootstrap interval (2,000 draws), data up to 2024-06.
Part B, forecasting: M2 vs M2 + purchases of the previous month (the latest month published at nowcast time).
Rule: lowest RMSE on validation 2022-07 to 2024-06; test opened only for the chosen model.

### Results
USD purchases: one outlier replaced (2019-06).

Part A, mediation (2016-02 to 2024-06, n = 101): purchases -> dollarization b = 0.553 (p < 0.001);
R-squared of the dollarization equation 0.534 with purchases (0.411 without).
| Variable | a: X -> purchases (p) | Indirect a*b [95% CI] | Direct (p) |
|---|---|---|---|
| Depreciation (scaled) | -0.047 (0.725) | -0.026 [-0.165, 0.154] | 1.006 (<0.001) |
| Rate spread | -0.047 (0.358) | -0.026 [-0.079, 0.032] | -0.052 (0.395) |
| Inflation yoy | -0.073 (0.001) | -0.041 [-0.076, -0.010] significant | 0.041 (0.113) |
| Log Brent (lag 1) | 0.614 (0.030) | 0.340 [-0.071, 0.643] | -0.039 (0.920) |
Inflation acts through USD purchases; its indirect and direct effects have opposite signs and offset each other,
which explains why it was insignificant in M2 (suppression).

Part B, forecasting: chosen on validation: M2 + USD purchases (previous month), RMSE 0.600 vs M2 0.621 vs naive 0.629.
Test: RMSE 0.503 vs naive 0.521 (ratio 0.966), MAE 0.373 vs 0.438 (ratio 0.853), better in 18 of 26 months, DM p = 0.868.

## Autocorrelation and normality (no HAC)
Candidates (script src/revision_autocorr.py): A; A + dy lag 4; A with purchases not cleaned; A with AR(4) errors (GLS).
In-sample: lag 4 and AR(4) errors remove autocorrelation (Ljung-Box(4) p = 0.135 and 0.918), A does not (p = 0.017).
Validation RMSE: A not cleaned 0.598, A 0.600, naive 0.629, GLS 0.667, A + lag 4 0.745.
Models that remove autocorrelation forecast worse -> autocorrelation at lag 4 is not used for forecasting.
FINAL FORECAST MODEL: M2 + USD purchases of the previous month, purchases NOT cleaned (2019-06 spike kept:
early presidential election, a real event). Test: RMSE 0.500 vs naive 0.521 (ratio 0.960), MAE 0.373 vs 0.438 (0.853),
better in 18 of 26 months, DM p = 0.838.

Inference without HAC: same model by GLS with AR(4) errors (rho = -0.165, -0.142, 0.013, -0.285).
Significant in both OLS and GLS: dollarization(t-1) (GLS p = 0.0003), scaled depreciation (1.053, p < 0.001),
USD purchases(t-1) (0.326, p = 0.003). Not significant: spread, inflation, Brent.
Normality: Jarque-Bera p = 0.000; with an event dummy for 2019-06 p = 0.451 (dummy 3.29 pp, p = 0.0001).
Non-normality is caused by one month (June 2019, early presidential election).

## Scenario analysis (src/scenarios.py, outputs/scenarios.csv)
Final model estimated on 2016-02 to 2026-08 (n = 127); 12 months ahead from 2026-08 (19.17%).
Level 1, exchange rate: 10th / 50th / 90th percentile of 12-month changes of the end-of-month USD/KZT since 2016:
-5.0% / +4.1% / +14.7% a year, spread evenly over 12 months.
Level 2, USD buying: 10th / 50th / 90th percentile of the last 36 months: 0.37 / 0.65 / 1.02% of deposits per month.
Spread, inflation, Brent held at last values. 80% intervals from 1,000 bootstrap paths of model errors.
Result (dollarization in 2027-08): from 15.9% (strong tenge, low buying) to 19.8% (weak tenge, high buying).
Dollarization falls in 8 of 9 scenarios; it rises only with a weak tenge and high USD buying (+0.66 pp).
No amber or red months: gradual moves never exceed 0.60 pp a month; signals react to sudden shocks -> stress scenario added.

Stress scenario: largest one-month weakening since 2016 (+17.6%, 2020-03) in the first month, then the baseline.
Dollarization jumps by about 2 pp in month 1 -> amber in all three USD-buying cases, no red (the jump is revaluation).
After 12 months: 18.7% / 19.4% / 20.4% (low / normal / high buying).
Limitation: USD buying is held at normal ranges during the shock; panic buying (as in real shocks) is not modelled.

## Deposit calculator (src/deposit_calculator.py, outputs/deposit_history.csv, outputs/deposit_calculator.csv)
History: one-year deposits opened 2016-01 to 2025-08 (n = 116), average NBK rates, end-of-month USD/KZT.
Tenge deposit won in 69% of months; average nominal return 11.2% vs 5.6%; average real return +1.7% vs -3.3%;
real return below zero in 16% vs 63% of months; USD deposit range -12.9% to +21.5%.
USD deposit won mainly before tenge shocks (deposits opened in 2018, early 2019, 2021).
Interpretation: households hold dollars as insurance against rare devaluations, at an average cost of about 5.6 pp a year.
Now (2026-08): tenge 14.6%, USD 0.9%; break-even weakening 13.6% a year (exceeded in 11% of past 12-month periods).
Calculator, 1,000,000 KZT: tenge deposit better in the strengthening and baseline scenarios; USD deposit better by
11,109 KZT in the p90 weakening scenario and by 84,363 KZT in the stress scenario.
Assumptions: market-average rates fixed at opening, no taxes or deposit-insurance limits, not financial advice.

## Rolling-origin backtest, interval coverage, asymmetric loss (src/backtest.py)
Model re-estimated each month on cleaned data up to the previous month; real-time inputs from raw data.
Period 2019-01 to 2026-08, 92 months.
RMSE 0.923 vs naive 1.120 (ratio 0.824); MAE 0.650 vs 0.777 (ratio 0.837); better in 58 of 92 months;
DM p = 0.137 (squared), 0.412 (asymmetric). Seasonal naive: RMSE ratio 3.96.
By year (RMSE ratio): 2019 1.04, 2020 0.60, 2021 0.92, 2022 0.91, 2023 0.76, 2024 0.70, 2025 1.57, 2026 0.57.
Worse in 2019 (June 2019 election) and 2025 (months of tenge appreciation).
Coverage: 80% interval 79% of months, 95% interval 91% (width 1.88 and 3.41 pp; intervals from empirical residual quantiles).
Asymmetric loss (missed rise weighted w): model/naive = 0.837 (w=1), 0.875 (2), 0.899 (3, main), 0.927 (5).
Caveat: specification chosen on data up to 2024-06, which overlaps the backtest; the strict test remains 2024-07 to 2026-08.