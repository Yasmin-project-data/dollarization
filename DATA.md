# Data audit (A2)

DRAFT written with AI help (see AI_USE.md, entry D02). The team must check every row against the sources and rewrite it in its own words. Items marked **TO CONFIRM** need information that is not in the repository.

Raw files in `data/raw/` are exactly as downloaded and are never edited by hand. The processed tables in `data/processed/` are produced by code only: `python src/update.py` rebuilds them (test: delete `data/processed/` and run it). Provenance of every number on the website: `ledger/evidence_ledger.csv`. Longer source notes: `data/raw/SOURCES.md`.

## 1. Source table

| Series | Source and identifier | Release and lag | Retrieved | Units | Frequency | Coverage in the repository |
|---|---|---|---|---|---|---|
| Household deposits by currency (all deposit types) | National Bank of Kazakhstan (NBK), "Household deposits in banks of Kazakhstan" (XLSX export) | about 2 weeks after month end (indicator card) or about 1 month (SOURCES.md): **TO CONFIRM** from the NBK calendar | 2026-10-04 | million tenge, end of month | monthly | 2010-01 to 2026-08 (200 months) |
| USD/KZT official rate | NBK, API `get_rates.cfm`, one request per day | daily | 2026-10-04 | tenge per USD | daily, averaged by month and end of month | 2010-01 to 2026-09 |
| Household deposit interest rates, tenge and foreign currency | NBK, "Interest rates on deposits by maturity and currency" (copied from the on-screen table) | monthly | 2026-10-04 | percent per year, average over all household deposits | monthly | 2010-01 to 2026-08 |
| Consumer price index, previous month = 100 | Bureau of National Statistics (Taldau), code KSP 261601 | early the following month | 2026-10-04 | percent, rounded to 0.1 | monthly | 2011-01 to 2026-09 |
| Brent crude oil price | IMF via FRED, `POILBREUSDM` | about 2 months | 2026-10-04 | USD per barrel | monthly | 1992-01 to 2026-07 |
| Households' net USD purchases at exchange offices | NBK, "Purchase and sale of cash foreign currency by exchange offices" (https://nationalbank.kz/ru/news/pokupkaprodazha-inostrannoy-valyuty-/rubrics/1539) | **TO CONFIRM** | 2026-11-27 | thousand USD (2016-2017) or million tenge (2018 on) | monthly | 2016-01 to 2026-10 (130 months) |

Official sources: all six series come from official publishers (NBK, Bureau of National Statistics, IMF).

## 2. Series built from them (transformations are named functions in the code)

| Series | Definition | Script |
|---|---|---|
| Dollarization | 100 x foreign-currency household deposits / all household deposits | `src/ingest.py` |
| Dollarization at a constant exchange rate | the same, with dollar deposits valued at the January 2016 rate | `src/ingest.py` |
| Depreciation | monthly change of the USD/KZT rate | `src/ingest.py`, `src/revision_*.py` |
| Rate spread | tenge deposit rate minus foreign-currency deposit rate | `src/ingest.py` |
| Inflation y/y | product of the last 12 monthly price changes | `src/ingest.py` |
| Purchases of the previous month | net USD purchases as a percentage of the previous month's total deposits | `src/build_fx_purchases.py` |
| Cleaned series | monthly changes beyond Q1 - 3 IQR or Q3 + 3 IQR from 2016-01 replaced by linear interpolation | `src/clean_data.py` |

## 3. Known gaps, breaks, revisions and units

| Item | What | Decision |
|---|---|---|
| Missing exchange rates | the NBK API has no rate for 2022-12-20 and for 2023-07-28 to 2023-08-28 | days carry the previous rate; the August 2023 monthly average (451.94) is taken from the NBK annual file (`data/raw/manual_values.csv`) |
| Month mislabelled in the NBK exchange-office file | the sheet "august_18" carries the title "September" | the month is taken from the sheet name; the script prints a warning |
| Duplicate sheet | a duplicate for 2019 ("7_1") | removed |
| Two unit systems | 2016-2017 in thousand USD, from 2018 in million tenge | 2016-2017 converted with the monthly average rate |
| Extreme months | for example March 2020 (dollarization +5.0 pp, tenge -9.5%) and March 2022 | replaced by interpolation in the cleaned tables; originals kept (`outputs/outlier_log.csv`) |
| Purchases of 2019-06 | extreme value | kept (treated as a real event, see `docs/data_cleaning_log.md`) |
| Brent for 2026-03 and 2026-06 | large jumps | **TO CONFIRM** against FRED (the cleaning log still says "[write result]") |
| Rounding of CPI | monthly values are rounded to 0.1, so computed y/y can differ from the official figure by about 0.1 pp | documented |
| Revisions | NBK deposit figures may be revised (December 2019 includes final turnovers per an NBK footnote) | **TO CONFIRM** by re-downloading before submission |
| Deposit rates | averages over all household deposits, not term-specific offers of a bank | stated as a limit on the website |
| Currency of the data | the deposit and rate series end in 2026-08 although later months are expected to have been published | **TO CONFIRM and refresh**: download deposits, rates and CPI for the latest months, then `python src/update.py` |

## 4. Release calendar for the next values

| Series | Last month in the repository | Next release (**TO CONFIRM** from the publisher's calendar) |
|---|---|---|
| Household deposits and deposit rates (NBK) | 2026-08 | the NBK publishes them monthly; months after August are already out |
| USD/KZT (NBK) | 2026-09 | every working day |
| CPI (Bureau of National Statistics) | 2026-09 | early each month |
| Brent (FRED) | 2026-07 | about two months after the month |
| Exchange-office purchases (NBK) | 2026-10 | **TO CONFIRM** |

## 5. One data problem found and handled (for the audit)

The NBK exchange-office statistics come in two unit systems (thousand USD until 2017, million tenge from 2018) and one sheet ("august_18") carries the title "September" inside the file. The build script (`src/build_fx_purchases.py`) converts the 2016-2017 values, takes the month from the sheet name, and prints a warning when the title disagrees. TEAM TO CONFIRM how and when these problems were found, and add it here in your own words.
