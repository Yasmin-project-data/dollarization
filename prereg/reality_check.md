# Reality Check: frozen forecast (written 2026-12-09, before the value is published)

The commit hash of this file is its time stamp. Nothing here is edited after the commit;
the result is added later in a new section at the end.

## Target
Official National Bank of Kazakhstan USD/KZT rate **for 11 December 2026**.
Source: https://nationalbank.kz/rss/get_rates.cfm?fdate=11.12.2026
On 2026-12-09 at 20:40 (UTC+5) the source returned "no information for the selected date".

## Information used
Last published value: **469.48** (rate for 10.12.2026, same source). Nothing published later is used.

## Frozen forecast
| Method | Point forecast | 80% interval |
|---|---|---|
| **naive** (headline and benchmark): the rate stays at the last value | **469.48** | **466.23 to 472.05** |

Why naive: in our 12-month exchange-rate backtest (src/fx_backtest.py) no method beat the naive
forecast (RMSE ratios 1.29 to 2.53), so the naive forecast stays the headline (prereg/prereg.md, section 5).

Interval: last value times exp of the 10th and 90th percentiles of one-working-day log changes of the
official rate, 2023-10-01 to 2026-09-30 (626 changes, data/raw/usd_kzt_daily_nbk_api.csv):
-0.694% and +0.545%.

## Scoring rule (fixed now)
- Error = actual minus forecast, in KZT and in %.
- Inside or outside the 80% interval.
- One observation cannot test calibration; it is reported as it is, whether the forecast is close or not.

## Fallback
If no rate is published for 11.12.2026, the target is the first official rate published after that date,
with the same point forecast and interval.
