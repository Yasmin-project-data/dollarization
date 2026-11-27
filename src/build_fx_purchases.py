# %%
"""Build a monthly series of households' net purchases of US dollars in exchange offices.

Source: NBK, "Purchase/sale of cash foreign currency by exchange offices", one Excel file per year,
one sheet per month, saved in data/raw/fx_exchange_offices/ (raw files are not changed).
Positive value = exchange offices sold more USD than they bought = households are net buyers of USD.

Two formats in the NBK files:
  2016-2017: purchase and sale in thousand USD (2017 also has a net column);
  2018 onwards: net sale already given, in million tenge.
2016-2017 values are converted to million tenge with the monthly average USD/KZT rate.
"""
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

RAW = Path("data/raw/fx_exchange_offices")
PROC = Path("data/processed")
MONTHS = {"январ": 1, "феврал": 2, "март": 3, "апрел": 4, "май": 5, "мая": 5, "июн": 6,
          "июл": 7, "август": 8, "сентябр": 9, "октябр": 10, "ноябр": 11, "декабр": 12}


MONTH_RE = r"(январ|феврал|март|апрел|мая|май|июн|июл|август|сентябр|октябр|ноябр|декабр)"


def month_from_name(name):
    """Month from the sheet name, e.g. 'январь_16' or 'апрель _17'."""
    m = re.search(MONTH_RE + r"\w*\D*(\d{2})\s*$", name.lower())
    return pd.Timestamp(2000 + int(m.group(2)), MONTHS[m.group(1)], 1) if m else None


def month_from_title(sheet):
    """Month from the title inside the sheet, e.g. 'январь 2021г.'."""
    text = " ".join(str(v) for v in sheet.iloc[:5].values.ravel() if pd.notna(v)).lower()
    m = re.search(MONTH_RE + r"\w*\s+(\d{4})", text)
    return pd.Timestamp(int(m.group(2)), MONTHS[m.group(1)], 1) if m else None


def find_month(name, sheet):
    """Use the sheet name; report any sheet whose title says a different month."""
    by_name, by_title = month_from_name(name), month_from_title(sheet)
    if by_name and by_title and by_name != by_title:
        print(f"  note: sheet '{name.strip()}' has title {by_title:%Y-%m}; sheet name used ({by_name:%Y-%m})")
    return by_name or by_title


def usd_net(sheet):
    """Return (net USD sale to households, unit) from the 'Всего по республике' row."""
    head = " ".join(str(v) for v in sheet.iloc[:5].values.ravel() if pd.notna(v)).lower()
    hdr_row = next(i for i in range(8) if (sheet.iloc[i] == "USD").any())
    usd_cols = [c for c in sheet.columns if sheet.iloc[hdr_row, c] == "USD"]
    total_row = next(i for i in range(len(sheet)) if str(sheet.iloc[i, 0]).strip().startswith("Всего"))
    row = pd.to_numeric(sheet.iloc[total_row], errors="coerce")
    if "нетто-продажа" in head:                      # 2017: purchase, sale, net (thousand USD)
        return row[usd_cols[2]], "thousand USD"
    if "покупка иностранной валюты" in head:         # 2016: purchase and sale (thousand USD)
        return row[usd_cols[1]] - row[usd_cols[0]], "thousand USD"
    return row[usd_cols[0]], "million KZT"           # 2018+: net, million tenge


records = {}
for f in sorted(RAW.glob("*.xls*")):
    for name, sheet in pd.read_excel(f, sheet_name=None, header=None).items():
        if sheet.empty:
            continue
        month = find_month(name, sheet)
        if month is None:
            continue
        value, unit = usd_net(sheet)
        records[month] = {"month": month, "value": value, "unit": unit, "file": f.name, "sheet": name}

fx = pd.DataFrame(records.values()).set_index("month").sort_index()
rate = pd.read_csv(PROC / "monthly.csv", parse_dates=["period"], index_col="period")["usd_kzt_avg"]
fx["usd_kzt_avg"] = rate.reindex(fx.index)
fx["net_usd_purchase_mln_kzt"] = np.where(fx["unit"] == "thousand USD",
                                          fx["value"] * fx["usd_kzt_avg"] / 1000, fx["value"])

full_range = pd.date_range(fx.index.min(), fx.index.max(), freq="MS")
missing = full_range.difference(fx.index)
print("Months found:", len(fx), "| from", fx.index.min().strftime("%Y-%m"), "to", fx.index.max().strftime("%Y-%m"))
print("Missing months:", [m.strftime("%Y-%m") for m in missing])
print("\nFirst and last rows:")
print(fx[["unit", "value", "net_usd_purchase_mln_kzt"]].iloc[[0, 1, 11, 12, 23, 24, -2, -1]].round(1).to_string())

out = fx[["net_usd_purchase_mln_kzt"]].reindex(full_range)
out.index.name = "period"
out.to_csv(PROC / "fx_purchases.csv")
print("\nSaved:", PROC / "fx_purchases.csv")

fig, ax = plt.subplots(figsize=(11, 4))
ax.bar(out.index, out["net_usd_purchase_mln_kzt"] / 1000, width=25)
ax.axvline(pd.Timestamp("2018-01-01"), color="grey", ls="--", lw=0.8)
ax.set_title("Households' net purchases of USD in exchange offices, bn KZT (dashed line: NBK format change)")
plt.tight_layout()
plt.show()