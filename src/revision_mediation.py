# %%
"""Households' USD purchases as a mediator, and as a new forecasting variable.

Part A (explanation, data up to 2024-06):
    X (depreciation, spread, inflation, Brent) -> USD purchases -> dollarization.
    Equation a: purchases on X.  Equation b: our M2 dollarization equation plus purchases.
    Indirect effect of X = a * b, 95% interval by bootstrap.
Part B (forecasting): M2 vs M2 + purchases of the PREVIOUS month (the only month already
    published when we nowcast). Chosen on validation 2022-07..2024-06; test opened only for the winner.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
import matplotlib.pyplot as plt
from pathlib import Path
from scipy import stats

proc, out = Path("data/processed"), Path("outputs")
out.mkdir(exist_ok=True)
clean = pd.read_csv(proc / "monthly_clean.csv", parse_dates=["period"], index_col="period")
raw = pd.read_csv(proc / "monthly.csv", parse_dates=["period"], index_col="period")
fxp = pd.read_csv(proc / "fx_purchases.csv", parse_dates=["period"], index_col="period")

START = "2016-01-01"
VAL_START, VAL_END, TEST_START = "2022-07-01", "2024-06-01", "2024-07-01"


def clean_3iqr(s, on_change=True):
    """Same cleaning rule as for the other series: 3 x IQR, replaced by interpolation."""
    s = s.copy()
    x = s.loc[START:]
    ch = x.diff() if on_change else x
    q1, q3 = ch.quantile([0.25, 0.75])
    iqr = q3 - q1
    bad = ch[(ch < q1 - 3 * iqr) | (ch > q3 + 3 * iqr)].index
    s.loc[bad] = np.nan
    return s.interpolate(limit_area="inside"), list(bad)


eom_clean, _ = clean_3iqr(np.log(raw["usd_kzt_eom"]))
eom_clean = np.exp(eom_clean)

# USD purchases as % of total deposits of the previous month (a flow, so cleaned on its level)
purch = fxp["net_usd_purchase_mln_kzt"] / raw["total"].shift(1) * 100
purch, purch_bad = clean_3iqr(purch, on_change=False)
print("USD purchases: outliers replaced:", [m.strftime("%Y-%m") for m in purch_bad])

y = clean["dollarization_pct"].loc[START:]
s_prev = y.shift(1) / 100
X_names = ["dep_scaled", "rate_spread", "inflation_yoy", "log_brent_lag1"]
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

# ---------------- PART A: mediation (explanation, data up to 2024-06) ----------------
a_data = d.loc[:VAL_END, ["dy", "y_L1", "purchases"] + X_names].dropna()


def fit_paths(df):
    eq_a = sm.OLS(df["purchases"], sm.add_constant(df[X_names])).fit()
    eq_b = sm.OLS(df["dy"], sm.add_constant(df[["y_L1", "purchases"] + X_names])).fit()
    return eq_a, eq_b


eq_a, eq_b = fit_paths(a_data)
b = eq_b.params["purchases"]
rng = np.random.default_rng(2026)
boot = []
for _ in range(2000):
    sample = a_data.iloc[rng.integers(0, len(a_data), len(a_data))]
    ba, bb = fit_paths(sample)
    boot.append([ba.params[x] * bb.params["purchases"] for x in X_names])
boot = np.array(boot)

rows = []
for i, x in enumerate(X_names):
    lo, hi = np.percentile(boot[:, i], [2.5, 97.5])
    rows.append({"variable": x,
                 "a: X -> purchases": eq_a.params[x], "p(a)": eq_a.pvalues[x],
                 "indirect a*b": eq_a.params[x] * b, "95% CI low": lo, "95% CI high": hi,
                 "significant indirect": not (lo <= 0 <= hi),
                 "direct (in eq. b)": eq_b.params[x], "p(direct)": eq_b.pvalues[x]})
med = pd.DataFrame(rows)
print(f"\nPART A - MEDIATION {a_data.index[0]:%Y-%m} to {a_data.index[-1]:%Y-%m}, n = {len(a_data)}")
print(f"b: purchases -> dollarization = {b:.3f} (p = {eq_b.pvalues['purchases']:.4f})")
print(f"Equation a R-squared = {eq_a.rsquared:.3f}; equation b R-squared = {eq_b.rsquared:.3f}")
print(med.round(4).to_string(index=False))
med.to_csv(out / "mediation_purchases.csv", index=False)

# ---------------- PART B: forecasting with purchases of the previous month ----------------
models = {
    "M2 eom rate x share(1-share)": d[["dy", "y_L1"] + X_names].dropna(),
    "M2 + USD purchases (previous month)": d[["dy", "y_L1"] + X_names + ["purchases_L1"]].dropna(),
}
actual = raw["dollarization_pct"]


def nowcast(eq, months):
    preds = {}
    for t in months:
        prev = t - pd.DateOffset(months=1)
        train = eq.loc[:prev]
        fit = sm.OLS(train["dy"], sm.add_constant(train.drop(columns="dy"))).fit()
        x_t = sm.add_constant(eq.drop(columns="dy"), has_constant="add").loc[[t]]
        preds[t] = y.loc[prev] + float(fit.predict(x_t).iloc[0])
    return pd.Series(preds)


def accuracy(fc):
    e_rw = fc["actual"] - fc["naive"]
    rmse_rw, mae_rw = np.sqrt((e_rw ** 2).mean()), e_rw.abs().mean()
    rows = []
    for col in fc.columns.drop("actual"):
        e = fc["actual"] - fc[col]
        rmse, mae = np.sqrt((e ** 2).mean()), e.abs().mean()
        if col == "naive":
            p = np.nan
        else:
            dlt = e ** 2 - e_rw ** 2
            n = len(dlt)
            dm = dlt.mean() / np.sqrt(dlt.var(ddof=1) / n) * np.sqrt((n - 1) / n)
            p = 2 * stats.t.sf(abs(dm), df=n - 1)
        rows.append({"forecast": col, "RMSE": rmse, "MAE": mae,
                     "RMSE ratio vs naive": rmse / rmse_rw, "MAE ratio vs naive": mae / mae_rw,
                     "better months": int((e.abs() < e_rw.abs()).sum()) if col != "naive" else np.nan,
                     "DM p": p})
    return pd.DataFrame(rows).sort_values("RMSE")


def forecasts(months, names):
    fc = pd.DataFrame({"actual": actual.loc[months], "naive": actual.shift(1).loc[months]}, index=months)
    for name in names:
        fc[name] = nowcast(models[name], months)
    return fc


val_months = models["M2 + USD purchases (previous month)"].loc[VAL_START:VAL_END].index
fc_val = forecasts(val_months, list(models))
acc_val = accuracy(fc_val)
chosen = acc_val[acc_val["forecast"].isin(models)].sort_values("RMSE")["forecast"].iloc[0]
print(f"\nPART B - VALIDATION {val_months[0]:%Y-%m} to {val_months[-1]:%Y-%m}, months = {len(val_months)}")
print(acc_val.round(3).to_string(index=False))
print(f"Chosen on validation: {chosen}")

test_months = models[chosen].loc[TEST_START:].index
fc_test = forecasts(test_months, [chosen])
acc_test = accuracy(fc_test)
print(f"\nPART B - TEST {test_months[0]:%Y-%m} to {test_months[-1]:%Y-%m}, months = {len(test_months)}")
print(acc_test.round(3).to_string(index=False))
acc_val.to_csv(out / "purchases_validation_accuracy.csv", index=False)
acc_test.to_csv(out / "purchases_test_accuracy.csv", index=False)

fig, axes = plt.subplots(2, 1, figsize=(11, 7))
axes[0].bar(purch.loc[START:].index, purch.loc[START:], width=25)
axes[0].set_title("Households' net USD purchases, % of total deposits (cleaned)")
axes[1].plot(fc_test.index, fc_test["actual"], color="black", lw=2.5, label="actual")
axes[1].plot(fc_test.index, fc_test["naive"], color="grey", ls=":", label="naive")
axes[1].plot(fc_test.index, fc_test[chosen], color="tab:orange", lw=1.8, label=chosen)
axes[1].set_title("Test: chosen model vs naive, %")
axes[1].legend(fontsize=8)
plt.tight_layout()
plt.show()