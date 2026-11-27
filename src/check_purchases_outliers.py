# %%
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

proc = Path("data/processed")
raw = pd.read_csv(proc / "monthly.csv", parse_dates=["period"], index_col="period")
fxp = pd.read_csv(proc / "fx_purchases.csv", parse_dates=["period"], index_col="period")

# USD purchases as % of total deposits of the previous month
p = (fxp["net_usd_purchase_mln_kzt"] / raw["total"].shift(1) * 100).loc["2016-01-01":].dropna()
q1, q3 = p.quantile([0.25, 0.75])
iqr = q3 - q1
low, high = q1 - 3 * iqr, q3 + 3 * iqr
outliers = (p < low) | (p > high)
print("Bounds (3 x IQR):", round(low, 2), "to", round(high, 2))
print("Outliers:")
print(p[outliers].round(2))

clean = p.copy()
clean[outliers] = None
clean = clean.interpolate(limit_area="inside")

fig, ax = plt.subplots(1, 3, figsize=(14, 4), gridspec_kw={"width_ratios": [1, 1, 3]})
ax[0].boxplot(p, whis=3)
ax[0].set_title("before")
ax[1].boxplot(clean, whis=3)
ax[1].set_title("after")
ax[1].set_ylim(ax[0].get_ylim())
ax[2].plot(p.index, p, color="lightgray", lw=2, label="before")
ax[2].plot(clean.index, clean, color="tab:blue", lw=1, label="after")
ax[2].legend()
ax[2].set_title("USD purchases, % of deposits")
fig.suptitle("Outlier cleaning of USD purchases (whiskers = 3 x IQR)")
plt.tight_layout()
plt.show()