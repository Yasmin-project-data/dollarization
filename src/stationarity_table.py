"""Unit-root table for the report (section 2), from outputs/stationarity_tests.csv and stationarity_extra.csv."""
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd

matplotlib.use("Agg")
out = Path("outputs")
t = pd.read_csv(out / "stationarity_tests.csv")
z = pd.read_csv(out / "stationarity_extra.csv")
names = {"dollarization_pct": "Dollarization, %", "depreciation_1m_pct": "Depreciation, 1 month, %",
         "rate_spread": "Rate spread", "inflation_yoy_pct": "Inflation, annual", "log_brent": "Brent (log)"}
rows = []
for key, label in names.items():
    for form, fname in [("level", "Level"), ("diff", "First difference")]:
        r = t[(t["series"] == key) & (t["form"] == form)].iloc[0]
        zz = z[(z["series"] == key) & (z["form"] == form)]
        za = f"{zz['ZA p'].iloc[0]:.3f} ({zz['ZA break'].iloc[0]})" if len(zz) else "n/a"
        rows.append([label, fname, f"{r['ADF p']:.3f}", f"{r['KPSS p']:.3f}", za])
tab = pd.DataFrame(rows, columns=["Series", "Form", "ADF p", "KPSS p", "Zivot-Andrews p (break)"])
tab.to_csv(out / "unit_root_table.csv", index=False)
print(tab.to_string(index=False))

NAVY, HEAD, BAND = "#1F3A5F", "#DCE6F1", "#F5F8FB"
fig, ax = plt.subplots(figsize=(9.5, 4.3), dpi=200)
ax.axis("off")
tb = ax.table(cellText=tab.values.tolist(), colLabels=list(tab.columns), cellLoc="center", loc="upper center",
              colWidths=[0.27, 0.19, 0.18, 0.18, 0.18])
tb.auto_set_font_size(False)
tb.set_fontsize(8.5)
tb.scale(1, 1.6)
for (r, c), cell in tb.get_celld().items():
    cell.set_edgecolor("#B8C4D2")
    cell.set_linewidth(0.6)
    if r == 0:
        cell.set_facecolor(HEAD)
        cell.set_text_props(weight="bold", color=NAVY)
    elif ((r - 1) // 2) % 2 == 1:
        cell.set_facecolor(BAND)
    if c in (0, 1) and r > 0:
        cell.get_text().set_ha("left")
        cell._loc = "left"
ax.set_title("Unit-root tests, monthly data from 2016. ADF: H0 unit root (small p = stationary). KPSS: H0 stationary (small p = not).",
             loc="left", fontsize=9.5, color=NAVY, weight="bold")
fig.savefig(out / "figures" / "unit_root_table.png", bbox_inches="tight", facecolor="white")
print("saved")
