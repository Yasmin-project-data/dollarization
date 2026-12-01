"""
Data cleaning for the revision: monthly.csv -> monthly_clean.csv and outlier_log.csv.

One place for the whole cleaning step, so that deleting data/processed/monthly_clean.csv
and running this script (or src/update.py) brings the file back exactly.
Before this file existed the cleaning was split: the six main series were cleaned by an
early version of src/revision_data_check.py (only in git history, commit 7fd5a47), and
the end-of-month exchange rate was added later by src/revision_m2.py.

Rule (see docs/data_cleaning_log.md): from 2016-01 onwards, a month is an outlier if the
monthly change is beyond Q1 - 3*IQR or Q3 + 3*IQR (Tukey far-out). The value is replaced
by linear interpolation. Changes are measured in logs for the exchange rates and Brent,
and in plain differences for the other series.

Reads:  data/processed/monthly.csv
Writes: data/processed/monthly_clean.csv, outputs/outlier_log.csv

Run from the project folder:
    python src/clean_data.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

PROC = Path("data/processed")
OUT = Path("outputs")
START = "2016-01-01"
IQR_MULTIPLIER = 3

# Six main model series; changes in logs for the ones in LOG_COLUMNS.
SERIES = ["dollarization_pct", "dollarization_const_pct", "usd_kzt_avg",
          "rate_spread", "inflation_yoy_pct", "brent_usd"]
LOG_COLUMNS = ["usd_kzt_avg", "brent_usd"]
# The end-of-month rate (used in the final model) is cleaned with the same rule.
EOM_COLUMN = "usd_kzt_eom"


def far_out_months(change, multiplier=IQR_MULTIPLIER):
    """Months whose change is beyond Q1 - m*IQR or Q3 + m*IQR."""
    q1, q3 = change.quantile([0.25, 0.75])
    iqr = q3 - q1
    return change[(change < q1 - multiplier * iqr) | (change > q3 + multiplier * iqr)].index


def clean_series(df, column, use_log):
    """Return the cleaned series and the log rows for one column."""
    series = df.loc[START:, column]
    change = np.log(series).diff() if use_log else series.diff()
    bad = far_out_months(change)
    rows = [{"series": column, "month": month.strftime("%Y-%m"),
             "old_value": round(series[month], 3), "change": round(change[month], 3)}
            for month in bad]
    cleaned = df[column].copy()
    cleaned.loc[bad] = np.nan
    return cleaned.interpolate(limit_area="inside"), rows


def build_clean(monthly):
    """Cleaned copy of the monthly table and the list of replaced values."""
    clean = monthly.copy()
    log_rows = []
    for column in SERIES:
        clean[column], rows = clean_series(monthly, column, column in LOG_COLUMNS)
        log_rows += rows
    clean[EOM_COLUMN], rows = clean_series(monthly, EOM_COLUMN, use_log=True)
    log_rows += rows
    return clean, pd.DataFrame(log_rows)


def main():
    monthly = pd.read_csv(PROC / "monthly.csv", parse_dates=["period"], index_col="period")
    clean, outlier_log = build_clean(monthly)
    clean.to_csv(PROC / "monthly_clean.csv")
    OUT.mkdir(exist_ok=True)
    outlier_log.to_csv(OUT / "outlier_log.csv", index=False)
    print(f"Cleaned {len(outlier_log)} values -> {PROC / 'monthly_clean.csv'}, "
          f"{OUT / 'outlier_log.csv'}")
    print(outlier_log.to_string(index=False))


if __name__ == "__main__":
    main()
