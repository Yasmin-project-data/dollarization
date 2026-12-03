"""
Regression table of the final dollarization model (purchases not cleaned), estimation sample
2016-02 to 2024-06 (same as src/revision_autocorr.py). Coefficient, standard error, t, p for
OLS (main) and GLS with AR(4) errors (check). Writes outputs/regression_final_model.csv and
outputs/figures/regression_final_model.png. Coefficients and p-values are checked against
outputs/chosen_model_ols_vs_gls.csv.
"""
import warnings
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.regression.linear_model import GLSAR

warnings.filterwarnings("ignore")
matplotlib.use("Agg")
proc, out = Path("data/processed"), Path("outputs")
clean = pd.read_csv(proc / "monthly_clean.csv", parse_dates=["period"], index_col="period")
raw = pd.read_csv(proc / "monthly.csv", parse_dates=["period"], index_col="period")
fxp = pd.read_csv(proc / "fx_purchases.csv", parse_dates=["period"], index_col="period")
START, VAL_END = "2016-01-01", "2024-06-01"


def clean_3iqr(s):
    s = s.copy()
    ch = s.loc[START:].diff()
    q1, q3 = ch.quantile([0.25, 0.75])
    iqr = q3 - q1
    s.loc[ch[(ch < q1 - 3 * iqr) | (ch > q3 + 3 * iqr)].index] = np.nan
    return s.interpolate(limit_area="inside")


eom = np.exp(clean_3iqr(np.log(raw["usd_kzt_eom"])))
purch_raw = fxp["net_usd_purchase_mln_kzt"] / raw["total"].shift(1) * 100
y = clean["dollarization_pct"].loc[START:]
s_prev = y.shift(1) / 100
d = pd.DataFrame({
    "dy": y.diff(),
    "y_L1": y.shift(1),
    "dep_scaled": (eom.pct_change() * 100).loc[START:] * s_prev * (1 - s_prev),
    "rate_spread": clean["rate_spread"].loc[START:],
    "inflation_yoy": clean["inflation_yoy_pct"].loc[START:],
    "log_brent_lag1": np.log(clean["brent_usd"]).shift(1).loc[START:],
    "purchases_raw_L1": purch_raw.shift(1).loc[START:],
})
cols = ["y_L1", "dep_scaled", "rate_spread", "inflation_yoy", "log_brent_lag1", "purchases_raw_L1"]
train = d.loc[:VAL_END, ["dy"] + cols].dropna()
X = sm.add_constant(train[cols])
ols = sm.OLS(train["dy"], X).fit()
gls_mod = GLSAR(train["dy"], X, rho=4)
gls = gls_mod.iterative_fit(maxiter=20)

labels = {
    "const": "Constant",
    "y_L1": "Dollarization, previous month (level)",
    "dep_scaled": "Revaluation term (rate change x s(1-s))",
    "rate_spread": "Rate spread (KZT minus USD deposits)",
    "inflation_yoy": "Inflation, annual",
    "log_brent_lag1": "Brent, log, previous month",
    "purchases_raw_L1": "Households' USD purchases, previous month",
}
tab = pd.DataFrame({
    "Variable": [labels[k] for k in ols.params.index],
    "OLS coef": ols.params.values, "OLS std. error": ols.bse.values,
    "OLS t": ols.tvalues.values, "OLS p": ols.pvalues.values,
    "GLS coef": gls.params.values, "GLS std. error": gls.bse.values,
    "GLS t": gls.tvalues.values, "GLS p": gls.pvalues.values,
}, index=ols.params.index)

ref = pd.read_csv(out / "chosen_model_ols_vs_gls.csv", index_col=0)
assert np.allclose(tab["OLS coef"], ref["OLS coef"]) and np.allclose(tab["OLS p"], ref["OLS p"])
assert np.allclose(tab["GLS coef"], ref["GLS coef"]) and np.allclose(tab["GLS p"], ref["GLS p"])
tab.to_csv(out / "regression_final_model.csv")
note = (f"Dependent variable: monthly change in dollarization (pp). n = {int(ols.nobs)} "
        f"({train.index[0]:%Y-%m} to {train.index[-1]:%Y-%m}). OLS: R² = {ols.rsquared:.3f}, "
        f"adj. R² = {ols.rsquared_adj:.3f}, F p = {ols.f_pvalue:.1e}. "
        f"GLS: AR(4) errors. Std. errors are not HAC; the GLS columns are the check.")
print(tab.round(4).to_string())
print(note)


def stars(p):
    return "***" if p < .01 else "**" if p < .05 else "*" if p < .1 else ""


def fmt_p(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


NAVY, HEAD, BAND = "#1F3A5F", "#DCE6F1", "#F5F8FB"
header = ["Variable", "OLS coef.", "Std. err.", "t-stat", "p-value", "GLS coef.", "Std. err.", "t-stat", "p-value"]
cells = [[r["Variable"],
          f"{r['OLS coef']:.3f}{stars(r['OLS p'])}", f"{r['OLS std. error']:.3f}", f"{r['OLS t']:.2f}", fmt_p(r["OLS p"]),
          f"{r['GLS coef']:.3f}{stars(r['GLS p'])}", f"{r['GLS std. error']:.3f}", f"{r['GLS t']:.2f}", fmt_p(r["GLS p"])]
         for _, r in tab.iterrows()]
fig, ax = plt.subplots(figsize=(11, 3.9), dpi=200)
ax.axis("off")
t = ax.table(cellText=cells, colLabels=header, cellLoc="center", loc="upper center",
             colWidths=[0.34] + [0.0825] * 8)
t.auto_set_font_size(False)
t.set_fontsize(9)
t.scale(1, 1.75)
for (r, c), cell in t.get_celld().items():
    cell.set_edgecolor("#B8C4D2")
    cell.set_linewidth(0.6)
    cell.set_text_props(family="DejaVu Sans")
    if c == 0 and r > 0:
        cell._loc = "left"
        cell.get_text().set_ha("left")
        cell.PAD = 0.03
    if r == 0:
        cell.set_facecolor(HEAD)
        cell.set_text_props(weight="bold", color=NAVY)
    elif r % 2 == 0:
        cell.set_facecolor(BAND)
fig.text(0.5, 0.935, "OLS (main model)", ha="center", fontsize=10, weight="bold", color=NAVY)
fig.text(0.5 + 0.0, 0.0, "", fontsize=1)
ax.set_title("Final model: monthly change in dollarization. OLS (main) and GLS with AR(4) errors (check)",
             fontsize=10, color=NAVY, weight="bold", loc="left", pad=6)
fig.text(0.01, 0.02, note + "\n* p<0.10, ** p<0.05, *** p<0.01.", fontsize=7.5, color="#444", va="bottom", wrap=True)
fig.texts[0].set_visible(False)
(out / "figures").mkdir(exist_ok=True)
fig.savefig(out / "figures" / "regression_final_model.png", bbox_inches="tight", facecolor="white")
print("saved")
