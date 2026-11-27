# %%
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
import matplotlib.pyplot as plt
from pathlib import Path
from statsmodels.stats.diagnostic import (acorr_breusch_godfrey, het_breuschpagan,
                                          acorr_ljungbox, breaks_cusumolsresid)
from statsmodels.stats.stattools import jarque_bera
from statsmodels.graphics.tsaplots import plot_acf

warnings.filterwarnings("ignore")
proc, out = Path("data/processed"), Path("outputs")
out.mkdir(exist_ok=True)
clean = pd.read_csv(proc / "monthly_clean.csv", parse_dates=["period"], index_col="period")
raw = pd.read_csv(proc / "monthly.csv", parse_dates=["period"], index_col="period")
fxp = pd.read_csv(proc / "fx_purchases.csv", parse_dates=["period"], index_col="period")
START, EST_END = "2016-01-01", "2024-06-01"


def clean_3iqr(s, on_change=True):
    """Same cleaning rule as for the other series: 3 x IQR, replaced by interpolation."""
    s = s.copy()
    x = s.loc[START:]
    ch = x.diff() if on_change else x
    q1, q3 = ch.quantile([0.25, 0.75])
    iqr = q3 - q1
    bad = ch[(ch < q1 - 3 * iqr) | (ch > q3 + 3 * iqr)].index
    s.loc[bad] = np.nan
    return s.interpolate(limit_area="inside")


eom_clean = np.exp(clean_3iqr(np.log(raw["usd_kzt_eom"])))
purch = clean_3iqr(fxp["net_usd_purchase_mln_kzt"] / raw["total"].shift(1) * 100, on_change=False)

y = clean["dollarization_pct"].loc[START:]
s_prev = y.shift(1) / 100
d = pd.DataFrame({
    "dy": y.diff(),
    "y_L1": y.shift(1),
    "dep_scaled": (eom_clean.pct_change() * 100).loc[START:] * s_prev * (1 - s_prev),
    "rate_spread": clean["rate_spread"].loc[START:],
    "inflation_yoy": clean["inflation_yoy_pct"].loc[START:],
    "log_brent_lag1": np.log(clean["brent_usd"]).shift(1).loc[START:],
})
for k in range(1, 4):
    d[f"dy_L{k}"] = d["dy"].shift(k)
    d[f"purchases_L{k}"] = purch.shift(k).loc[START:]
months = pd.get_dummies(d.index.month, prefix="m", drop_first=True, dtype=float)
months.index = d.index
month_cols = list(months.columns)
d = pd.concat([d, months], axis=1)

base_x = ["y_L1", "dep_scaled", "rate_spread", "inflation_yoy", "log_brent_lag1"]


def spec_cols(p, m, seas):
    """p-1 lags of the change in dollarization, purchases lags 1..m, optional month dummies."""
    return (base_x + [f"dy_L{k}" for k in range(1, p)]
            + [f"purchases_L{k}" for k in range(1, m + 1)] + (month_cols if seas else []))


# ---------- 1. Lag and seasonality selection on one common sample ----------
common = d.loc[:EST_END, ["dy"] + spec_cols(3, 3, True)].dropna().index
grid = []
for p in range(1, 4):
    for m in range(1, 4):
        for seas in (False, True):
            f = d.loc[common]
            fit = sm.OLS(f["dy"], sm.add_constant(f[spec_cols(p, m, seas)])).fit()
            grid.append({"dy lags": p - 1, "purchase lags": m, "month dummies": seas,
                         "AIC": fit.aic, "BIC": fit.bic})
grid = pd.DataFrame(grid)
print(f"Common sample {common[0]:%Y-%m} to {common[-1]:%Y-%m}, n = {len(common)}")
print(grid.sort_values("BIC").round(2).to_string(index=False))
best_aic, best_bic = grid.loc[grid["AIC"].idxmin()], grid.loc[grid["BIC"].idxmin()]
chosen = best_bic if best_bic["AIC"] - best_aic["AIC"] < 2 else best_aic
p, m, seas = int(chosen["dy lags"]) + 1, int(chosen["purchase lags"]), bool(chosen["month dummies"])
print(f"\nChosen: dy lags = {p - 1}, purchase lags = {m}, month dummies = {seas} "
      "(BIC choice kept if within 2 AIC points)")
grid.to_csv(out / "final_lag_grid.csv", index=False)

# ---------- 2. Diagnostics of the chosen model (longest available sample) ----------
cols = spec_cols(p, m, seas)
f = d.loc[:EST_END, ["dy"] + cols].dropna()
X = sm.add_constant(f[cols])
ols = sm.OLS(f["dy"], X).fit()
hac = sm.OLS(f["dy"], X).fit(cov_type="HAC", cov_kwds={"maxlags": 12})
resid = ols.resid
print(f"\nEstimation sample {f.index[0]:%Y-%m} to {f.index[-1]:%Y-%m}, n = {len(f)}, R-squared = {ols.rsquared:.3f}")
if seas:
    ft = ols.f_test(" = 0, ".join(month_cols) + " = 0")
    print(f"Month dummies jointly: F = {float(np.squeeze(ft.fvalue)):.2f}, p = {float(ft.pvalue):.4f}")

diag = pd.DataFrame([
    ["Breusch-Godfrey (4)", acorr_breusch_godfrey(ols, nlags=4, result_object=False)[1]],
    ["Breusch-Godfrey (12)", acorr_breusch_godfrey(ols, nlags=12, result_object=False)[1]],
    ["Ljung-Box (12)", acorr_ljungbox(resid, lags=[12], return_df=True)["lb_pvalue"].iloc[0]],
    ["Breusch-Pagan", het_breuschpagan(resid, X)[1]],
    ["Jarque-Bera", jarque_bera(resid)[1]],
    ["CUSUM", breaks_cusumolsresid(resid, ddof=X.shape[1])[1]],
], columns=["test", "p-value"])
diag["problem at 5%"] = diag["p-value"] < 0.05
print("\nResidual diagnostics:")
print(diag.round(3).to_string(index=False))

show = [c for c in X.columns if c not in month_cols]
coef = pd.DataFrame({"coef": ols.params, "p (OLS)": ols.pvalues, "p (HAC)": hac.pvalues}).loc[show]
print("\nCoefficients (month dummies not shown):")
print(coef.round(4).to_string())

levels = ["y_L1", "dep_scaled", "rate_spread", "inflation_yoy", "log_brent_lag1"]
F = float(np.squeeze(ols.f_test(" = 0, ".join(levels) + " = 0").fvalue))
print(f"\nBounds test: F = {F:.2f} [5%: 2.86/4.01, 1%: 3.74/5.06]; "
      f"t = {ols.tvalues['y_L1']:.2f} [5%: -2.86/-3.99, 1%: -3.43/-4.60]")

diag.to_csv(out / "final_model_diagnostics.csv", index=False)
coef.to_csv(out / "final_model_coefficients.csv")

fig, axes = plt.subplots(2, 1, figsize=(10, 7))
axes[0].plot(resid.index, resid)
axes[0].axhline(0, color="grey", lw=0.8)
axes[0].set_title("Chosen model: residuals over time")
plot_acf(resid, lags=24, ax=axes[1], title="ACF of residuals")
plt.tight_layout()
plt.show()