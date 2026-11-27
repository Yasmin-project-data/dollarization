# %%
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
import matplotlib.pyplot as plt
from pathlib import Path
from statsmodels.stats.diagnostic import (acorr_breusch_godfrey, het_breuschpagan,
                                          acorr_ljungbox, breaks_cusumolsresid)
from statsmodels.stats.stattools import jarque_bera, durbin_watson
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.tsa.stattools import adfuller, kpss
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
    "purchases": purch.loc[START:],
    "purchases_L1": purch.shift(1).loc[START:],
})

# ---------- 1. Stationarity of the new variable ----------
p = d["purchases"].loc[:EST_END].dropna()
print("USD purchases: ADF p =", round(adfuller(p, regression="c", autolag="AIC")[1], 3),
      "| KPSS p =", round(kpss(p, regression="c", nlags="auto")[1], 3),
      "(ADF p < 0.05 and KPSS p > 0.05 -> stationary, I(0))")

# ---------- 2. Final model: M2 + USD purchases of the previous month ----------
x_cols = ["y_L1", "dep_scaled", "rate_spread", "inflation_yoy", "log_brent_lag1", "purchases_L1"]
f = d.loc[:EST_END, ["dy"] + x_cols].dropna()
X = sm.add_constant(f[x_cols])
ols = sm.OLS(f["dy"], X).fit()
hac = sm.OLS(f["dy"], X).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
resid = ols.resid
print(f"\nEstimation sample {f.index[0]:%Y-%m} to {f.index[-1]:%Y-%m}, n = {len(f)}")

# Same rows, model without purchases, for comparison
m2 = sm.OLS(f["dy"], sm.add_constant(f[x_cols[:-1]])).fit()
print(f"R-squared: {ols.rsquared:.3f} (M2 on the same months: {m2.rsquared:.3f})")
print(f"AIC: {ols.aic:.2f} (M2: {m2.aic:.2f}) | BIC: {ols.bic:.2f} (M2: {m2.bic:.2f})")

# ---------- 3. Residual diagnostics ----------
diag = pd.DataFrame([
    ["Breusch-Godfrey (4)", "no autocorrelation", acorr_breusch_godfrey(ols, nlags=4, result_object=False)[1]],
    ["Ljung-Box (12)", "no autocorrelation", acorr_ljungbox(resid, lags=[12], return_df=True)["lb_pvalue"].iloc[0]],
    ["Breusch-Pagan", "homoskedastic", het_breuschpagan(resid, X)[1]],
    ["Jarque-Bera", "normal residuals", jarque_bera(resid)[1]],
    ["CUSUM", "stable coefficients", breaks_cusumolsresid(resid, ddof=X.shape[1])[1]],
], columns=["test", "H0", "p-value"])
diag["problem at 5%"] = diag["p-value"] < 0.05
print("\nResidual diagnostics:")
print(diag.round(3).to_string(index=False))
print("Durbin-Watson:", round(durbin_watson(resid), 2))

# ---------- 4. Multicollinearity ----------
vif = pd.Series([variance_inflation_factor(X.values, i) for i in range(1, X.shape[1])], index=x_cols)
print("\nVIF (above 10 = strong multicollinearity):")
print(vif.round(2).to_string())

# ---------- 5. Coefficients ----------
coef = pd.DataFrame({"coef": ols.params, "p (OLS)": ols.pvalues, "p (HAC)": hac.pvalues})
print("\nCoefficients:")
print(coef.round(4).to_string())

# ---------- 6. Bounds test (PSS 2001, case III, k = 4; purchases treated as a short-run I(0) term) ----------
levels = ["y_L1", "dep_scaled", "rate_spread", "inflation_yoy", "log_brent_lag1"]
F = float(np.squeeze(ols.f_test(" = 0, ".join(levels) + " = 0").fvalue))
t_a = ols.tvalues["y_L1"]
print(f"\nBounds test: F = {F:.2f} [5%: 2.86/4.01, 1%: 3.74/5.06]; "
      f"t = {t_a:.2f} [5%: -2.86/-3.99, 1%: -3.43/-4.60]")
alpha = ols.params["y_L1"]
print("alpha:", round(alpha, 4), "| half-life, months:",
      round(np.log(0.5) / np.log(1 + alpha), 1) if -1 < alpha < 0 else "n/a")

diag.to_csv(out / "final_model_diagnostics.csv", index=False)
coef.to_csv(out / "final_model_coefficients.csv")

# ---------- 7. Residual plots ----------
fig, axes = plt.subplots(2, 1, figsize=(10, 7))
axes[0].plot(resid.index, resid)
axes[0].axhline(0, color="grey", lw=0.8)
axes[0].set_title("Final model: residuals over time")
plot_acf(resid, lags=24, ax=axes[1], title="ACF of residuals")
plt.tight_layout()
plt.show()