# %%
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
from pathlib import Path
from scipy import stats
from statsmodels.regression.linear_model import GLSAR
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.stats.stattools import jarque_bera

warnings.filterwarnings("ignore")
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
    return s.interpolate(limit_area="inside")


eom_clean = np.exp(clean_3iqr(np.log(raw["usd_kzt_eom"])))
purch_raw = fxp["net_usd_purchase_mln_kzt"] / raw["total"].shift(1) * 100
purch = clean_3iqr(purch_raw, on_change=False)

y = clean["dollarization_pct"].loc[START:]
s_prev = y.shift(1) / 100
d = pd.DataFrame({
    "dy": y.diff(),
    "y_L1": y.shift(1),
    "dep_scaled": (eom_clean.pct_change() * 100).loc[START:] * s_prev * (1 - s_prev),
    "rate_spread": clean["rate_spread"].loc[START:],
    "inflation_yoy": clean["inflation_yoy_pct"].loc[START:],
    "log_brent_lag1": np.log(clean["brent_usd"]).shift(1).loc[START:],
    "purchases_L1": purch.shift(1).loc[START:],
    "purchases_raw_L1": purch_raw.shift(1).loc[START:],
})
d["dy_L4"] = d["dy"].shift(4)

base_x = ["y_L1", "dep_scaled", "rate_spread", "inflation_yoy", "log_brent_lag1"]
models = {
    "A current": (base_x + ["purchases_L1"], "ols"),
    "A + dy lag 4": (base_x + ["purchases_L1", "dy_L4"], "ols"),
    "A, purchases not cleaned": (base_x + ["purchases_raw_L1"], "ols"),
    "A with AR(4) errors (GLS)": (base_x + ["purchases_L1"], "glsar"),
}
actual = raw["dollarization_pct"]


def fit(train, cols, kind):
    """Return coefficients, AR coefficients of the error, residuals u and innovations e."""
    X = sm.add_constant(train[cols])
    if kind == "ols":
        res = sm.OLS(train["dy"], X).fit()
        rho = np.zeros(0)
    else:
        mod = GLSAR(train["dy"], X, rho=4)
        res = mod.iterative_fit(maxiter=20)
        rho = np.asarray(mod.rho)
    u = train["dy"] - X @ res.params
    e = u.copy()
    for k, r in enumerate(rho, start=1):
        e = e - r * u.shift(k)
    return res, rho, u, e.dropna()


# ---------- 1. In-sample diagnostics (data up to 2024-06) ----------
rows = []
for name, (cols, kind) in models.items():
    train = d.loc[:VAL_END, ["dy"] + cols].dropna()
    res, rho, u, e = fit(train, cols, kind)
    lb = acorr_ljungbox(e, lags=[4, 12], return_df=True)["lb_pvalue"]
    rows.append({"model": name, "n": len(train),
                 "Ljung-Box(4) p": lb.iloc[0], "Ljung-Box(12) p": lb.iloc[1],
                 "Jarque-Bera p": jarque_bera(e)[1],
                 "largest |error|": e.abs().max(), "month of largest": e.abs().idxmax().strftime("%Y-%m")})
diag = pd.DataFrame(rows)
print("IN-SAMPLE DIAGNOSTICS (p > 0.05 = no problem)")
print(diag.round(3).to_string(index=False))


# ---------- 2. Validation and test nowcasts ----------
def nowcast(cols, kind, months_list):
    eq = d[["dy"] + cols].dropna()
    preds = {}
    for t in months_list:
        prev = t - pd.DateOffset(months=1)
        train = eq.loc[:prev]
        res, rho, u, _ = fit(train, cols, kind)
        x_t = sm.add_constant(eq[cols], has_constant="add").loc[[t]]
        pred = float((x_t.values @ res.params.values)[0])
        for k, r in enumerate(rho, start=1):      # carry over the predictable part of past errors
            pred += r * u.iloc[-k]
        preds[t] = y.loc[prev] + pred
    return pd.Series(preds)


def accuracy(fc):
    e_rw = fc["actual"] - fc["naive"]
    rmse_rw, mae_rw = np.sqrt((e_rw ** 2).mean()), e_rw.abs().mean()
    out_rows = []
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
        out_rows.append({"forecast": col, "RMSE": rmse, "MAE": mae,
                         "RMSE ratio vs naive": rmse / rmse_rw, "MAE ratio vs naive": mae / mae_rw,
                         "better months": int((e.abs() < e_rw.abs()).sum()) if col != "naive" else np.nan,
                         "DM p": p})
    return pd.DataFrame(out_rows).sort_values("RMSE")


def forecasts(months_list, names):
    fc = pd.DataFrame({"actual": actual.loc[months_list],
                       "naive": actual.shift(1).loc[months_list]}, index=months_list)
    for name in names:
        cols, kind = models[name]
        fc[name] = nowcast(cols, kind, months_list)
    return fc


val_months = d.loc[VAL_START:VAL_END].index
acc_val = accuracy(forecasts(val_months, list(models)))
chosen = acc_val[acc_val["forecast"].isin(models)].sort_values("RMSE")["forecast"].iloc[0]
print(f"\nVALIDATION {val_months[0]:%Y-%m} to {val_months[-1]:%Y-%m}")
print(acc_val.round(3).to_string(index=False))
print(f"Chosen on validation: {chosen}")

test_months = d[["dy"] + models[chosen][0]].dropna().loc[TEST_START:].index
acc_test = accuracy(forecasts(test_months, [chosen]))
print(f"\nTEST {test_months[0]:%Y-%m} to {test_months[-1]:%Y-%m}, months = {len(test_months)}")
print(acc_test.round(3).to_string(index=False))

diag.to_csv(out / "autocorr_diagnostics.csv", index=False)
acc_val.to_csv(out / "autocorr_validation.csv", index=False)
acc_test.to_csv(out / "autocorr_test.csv", index=False)

# %%
# Inference for the chosen model without HAC: regression with AR(4) errors (feasible GLS)
cols = base_x + ["purchases_raw_L1"]
train = d.loc[:VAL_END, ["dy"] + cols].dropna()
X = sm.add_constant(train[cols])
ols = sm.OLS(train["dy"], X).fit()
gls_mod = GLSAR(train["dy"], X, rho=4)
gls = gls_mod.iterative_fit(maxiter=20)
table = pd.DataFrame({"OLS coef": ols.params, "OLS p": ols.pvalues,
                      "GLS coef": gls.params, "GLS p": gls.pvalues})
print("\nCHOSEN MODEL: OLS vs GLS with AR(4) errors")
print(table.round(4).to_string())
print("AR coefficients of the error:", np.round(gls_mod.rho, 3))

# Normality check with an event dummy for June 2019 (early presidential election)
train2 = train.copy()
train2["d_2019_06"] = (train2.index == "2019-06-01").astype(float)
ols2 = sm.OLS(train2["dy"], sm.add_constant(train2[cols + ["d_2019_06"]])).fit()
print("\nJarque-Bera p without dummy:", round(jarque_bera(ols.resid)[1], 3),
      "| with June 2019 dummy:", round(jarque_bera(ols2.resid)[1], 3))
print("June 2019 dummy: coef =", round(ols2.params["d_2019_06"], 2),
      ", p =", round(ols2.pvalues["d_2019_06"], 4))
table.to_csv(out / "chosen_model_ols_vs_gls.csv")