# Data sources

## Household deposits by currency
- File: deposits_individuals_nbk.xlsx
- Publisher: National Bank of the Republic of Kazakhstan (NBK)
- URL: https://nationalbank.kz/ru/depositspopulation/vklady-naseleniya-v-bankah-kazahstana
- Navigation path: nationalbank.kz → Statistics → Monetary and banking statistics → Household deposits in banks of Kazakhstan
- Indicators selected: all breakdowns by deposit type and currency (national / foreign); "Total" not selected but included in export
- Period selected on website: 2010-01-01 to 2026-09-30
- Period in file: 2010-01 to 2026-08 (200 monthly observations; September 2026 not yet published)
- Retrieved: 2026-10-04
- Frequency: monthly, end of period
- Units: million KZT
- Date format in file: MM.YY (e.g. 01.10 = January 2010)
- Publication lag: about 1 month
- Format: XLSX, exported manually from the NBK website
- Note: includes non-resident accounts (NBK footnote)
- Note: December 2019 data include final turnovers (NBK footnote)
- Revisions: to be checked

## USD/KZT official exchange rate, daily
- File: usd_kzt_daily_nbk_api.csv
- Publisher: National Bank of the Republic of Kazakhstan (NBK)
- API query: https://nationalbank.kz/rss/get_rates.cfm?fdate=DD.MM.YYYY (one request per calendar day)
- Downloaded by: src/download_rates.py
- Period: 2010-01-01 to 2026-09-30
- Retrieved: 2026-10-04
- Frequency: daily official rate; converted to monthly average and end-of-month in src/ingest.py
- Note: XLSX export on the NBK website returned AUD regardless of currency selected, and the PDF report had unreadable pages, so the official NBK API was used
- Gaps: 2022-12-20 and 2023-07-28 to 2023-08-28 are missing both from the API and from the NBK website report (checked 2026-10-04)
- Gap handling: missing days filled with the previous available rate; for August 2023 the monthly average is taken from manual_values.csv instead (only 4 daily values available)
- Weekends without a published rate (e.g. 2010-10-16/17) are filled with the previous business day's rate

## Manually transcribed values
- File: manual_values.csv
- Contents: USD/KZT official monthly average for August 2023, transcribed by hand from the NBK file "2023 год" at https://nationalbank.kz/ru/news/oficialnye-kursy
- Reason: daily rates for 2023-07-28 to 2023-08-28 are missing from both the NBK API and the NBK website report; only 4 daily values remain for August 2023
- Retrieved: 2026-10-04

## Household deposit interest rates by currency
- File: deposit_rates_nbk.xlsx
- Publisher: National Bank of the Republic of Kazakhstan (NBK)
- URL: https://nationalbank.kz/ru/interestratesofbanksonat/stavki-voznagrazhdeniya-bankov-po-privlechennym-depozitampo-srokam-i-vidam-valyut
- Navigation path: nationalbank.kz → Statistics → Monetary and banking statistics → Interest rates on deposits by maturity and currency
- Period in file: 2010-01 to 2026-08 (200 months)
- Retrieved: 2026-10-04
- Frequency: monthly, percent per year
- Method: XLSX export on the website ignores the selected period (returns only the default latest data), so the on-screen table was copied (copy-paste, not retyped) into Excel and saved without edits
- Layout: months across columns (KZT and СКВ = freely convertible currency), deposit types down the rows; row "Депозиты физических лиц" = overall average rate used in the model
- Note: when pasted, Excel converted month headers "MM.YY" into dates (2010-2012 as day.month of 2026, from 2013 as month.year); decoded back in src/ingest.py (decode_month_header) and checked for 200 consecutive months
- Note: "-" in the table means not published

## Consumer price index (CPI), month on month
- File: cpi_mom_taldau.xls
- Publisher: Bureau of National Statistics, Agency for Strategic Planning and Reforms of the Republic of Kazakhstan
- Source system: Taldau (https://taldau.stat.gov.kz)
- Indicator: Индекс потребительских цен, code КСП 261601, unit: percent, frequency: month
- Classification: Republic of Kazakhstan; reporting period to previous period; all goods and services
- Period in file: 2011-01 to 2026-09 (189 months; earliest available in Taldau)
- Retrieved: 2026-10-04
- Format: XLS (old Excel format; read with the xlrd package)
- Transformations (src/ingest.py): chained into an index (December 2010 = 100); year-on-year inflation = product of the last 12 monthly changes
- Note: monthly values are rounded to 0.1, so computed y/y inflation can differ from the official y/y figure by about 0.1 pp
- Note: stat.gov.kz dynamic tables only offer monthly CPI from 2022, so Taldau was used

## Brent crude oil price
- File: brent_fred.csv
- Publisher: International Monetary Fund, via Federal Reserve Bank of St. Louis (FRED)
- Series: POILBREUSDM - Global price of Brent Crude, U.S. Dollars per Barrel, monthly, not seasonally adjusted
- URL: https://fred.stlouisfed.org/graph/fredgraph.csv?id=POILBREUSDM (free, no API key)
- Downloaded by: src/download_oil.py
- Retrieved: 2026-10-04
- Note: dates in the file are the first day of each month; converted to monthly periods in src/ingest.py
- Period in file: 1992-01 to 2026-07 (415 months)
- Publication lag: about 2 months (August 2026 not yet available on 2026-10-04)

## Households' net purchases of US dollars (exchange offices)
- Files: data/raw/fx_exchange_offices/ (11 Excel files, one per year, one sheet per month, named "month_YY")
- Publisher: National Bank of the Republic of Kazakhstan (NBK)
- Table title (as recorded by the team): "Purchase/sale of cash foreign currency by exchange offices of the Republic of Kazakhstan"
- URL: https://nationalbank.kz/ru/news/pokupkaprodazha-inostrannoy-valyuty-/rubrics/1539 (page title: "Покупка/продажа иностранной валюты"; address given by Yasmin, opens on 2026-12-02)
- Retrieved: 2026-11-27 (date given by Yasmin; the files were added to the repository on 2026-12-01)
- File names: the 11 files were renamed on 2026-12-01 from their original download names to short ASCII names (`NN_nbk_offices_YYYY.xls`, NN = the order in which src/build_fx_purchases.py reads them) because the longest original name made `git clone` fail on Windows ("Filename too long"). The content was not changed: the series built from them is byte-identical before and after. Year in the new name = year on the first sheet of the file. Original names: 2016 "Покупкапродажа наличной иностранной валюты обменными пунктами Республики Казахстан январьдекабрь 2016г.xlsx"; 2017 "покпродрус201712.xls"; 2018 "покпродрус201812.xls"; 2019 "Сайт рус7.xls"; 2020 "Сайт рус14 (1).xls"; 2021 "Сайт рус14.xls"; 2022 "1222 рус.xls"; 2023 "1223 рус.xls"; 2024 "1224 рус.xls"; 2025 "1225 рус.xls"; 2026 "1026 рус.xls" (January to October).
- Period used: 2016-01 to 2026-10 (130 monthly values), built by src/build_fx_purchases.py into data/processed/fx_purchases.csv
- Frequency: monthly
- Units: 2016-2017 files give purchase and sale in thousand USD (2016: net = sale - purchase; 2017: net given as a column); from 2018 the net sale is given in million tenge. 2016-2017 values are converted to million tenge with the monthly average USD/KZT rate.
- Variable: net USD purchases = sales minus purchases of USD by exchange offices in the "Total" row, USD column. Positive means households were net buyers of dollars. In the model it is divided by the previous month's total household deposits.
- Known data problems (all handled in src/build_fx_purchases.py, see docs/data_cleaning_log.md): the sheet named "august_18" is titled "September" inside the file (the script takes the month from the sheet name and prints a warning); a duplicate sheet for 2019 ("7_1") was removed; two formats of the NBK files (see Units)
- Revisions: not checked (TO CONFIRM)
- Note: cash purchases at exchange offices are only a part of households' dollar buying (bank transfers and card conversions are not covered)
