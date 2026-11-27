# %%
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

START = "2016-01-01"
VAL_START, VAL_END = "2022-07-01", "2024-06-01"     # validation: used to choose the model
TEST_START = "2024-07-01"                           # test: opened only after the choice

# End-of-month rate cleaned with the same rule as the other series (3 x IQR on log change)
eom = raw["usd_kzt_eom"].copy()
ch = np.log(eom.loc[START:]).diff()
q1, q3 = ch.quantile([0.25, 0.75])
iqr = q3 - q1
bad = ch[(ch < q1 - 3 * iqr) | (ch > q3 + 3 * iqr)].index
eom_clean = eom.copy()
eom_clean.loc[bad] = np.nan
eom_clean = eom_clean.interpolate(limit_area="inside")

y = clean["dollarization_pct"].loc[START:]
s_prev = y.shift(1) / 100
scale = s_prev * (1 - s_prev)
dep_avg = (clean["usd_kzt_avg"].pct_change() * 100).loc[START:]
dep_eom = (eom_clean.pct_change() * 100).loc[START:]

base = pd.DataFrame({
    "dy": y.diff(),
    "y_L1": y.shift(1),
    "rate_spread": clean["rate_spread"].loc[START:],
    "inflation_yoy": clean["inflation_yoy_pct"].loc[START:],
    "log_brent_lag1": np.log(clean["brent_usd"]).shift(1).loc[START:],
})


def with_terms(**terms):
    eq = base.copy()
    for name, series in terms.items():
        eq[name] = series
    return eq.dropna()


# Candidate models, all ARDL(1,0,0,0,0) in error-correction form
models = {
    "M0 average rate": with_terms(dep_avg=dep_avg),
    "M1 end-of-month rate": with_terms(dep_eom=dep_eom),
    "M2 eom rate x share(1-share)": with_terms(dep_scaled=dep_eom * scale),
    "M2 asymmetric": with_terms(dep_up_scaled=dep_eom.clip(lower=0) * scale,
                                dep_down_scaled=dep_eom.clip(upper=0) * scale),
    "M2 reduced (no spread, inflation, Brent)": pd.DataFrame({
        "dy": base["dy"], "y_L1": base["y_L1"], "dep_scaled": dep_eom * scale}).dropna(),
}

actual = raw["dollarization_pct"]


def nowcast(eq, months):
    """One-month-ahead nowcasts, re-estimated each month on data before that month."""
    preds = {}
    for t in months:
        prev = t - pd.DateOffset(months=1)
        train = eq.loc[:prev]
        fit = sm.OLS(train["dy"], sm.add_constant(train.drop(columns="dy"))).fit()
        x_t = sm.add_constant(eq.drop(columns="dy"), has_constant="add").loc[[t]]
        preds[t] = y.loc[prev] + float(fit.predict(x_t).iloc[0])
    return pd.Series(preds)


def forecasts(months, model_names):
    fc = pd.DataFrame({"actual": actual.loc[months]}, index=months)
    fc["naive"] = actual.shift(1).loc[months]
    fc["seasonal naive"] = actual.shift(12).loc[months]
    for name in model_names:
        fc[name] = nowcast(models[name], months)
    return fc


def dm_test(e_model, e_bench):
    dlt = e_model ** 2 - e_bench ** 2
    n = len(dlt)
    dm = dlt.mean() / np.sqrt(dlt.var(ddof=1) / n) * np.sqrt((n - 1) / n)
    return dm, 2 * stats.t.sf(abs(dm), df=n - 1)


def accuracy(fc):
    e_rw = fc["actual"] - fc["naive"]
    rmse_rw, mae_rw = np.sqrt((e_rw ** 2).mean()), e_rw.abs().mean()
    rows = []
    for col in fc.columns.drop("actual"):
        e = fc["actual"] - fc[col]
        rmse, mae = np.sqrt((e ** 2).mean()), e.abs().mean()
        dm, p = dm_test(e, e_rw) if col != "naive" else (np.nan, np.nan)
        rows.append({"forecast": col, "RMSE": rmse, "MAE": mae,
                     "RMSE ratio vs naive": rmse / rmse_rw, "MAE ratio vs naive": mae / mae_rw,
                     "better months": int((e.abs() < e_rw.abs()).sum()) if col != "naive" else np.nan,
                     "DM p": p})
    return pd.DataFrame(rows).sort_values("RMSE")


# ---------- STAGE 1: validation only (test period is not touched) ----------
val_months = models["M0 average rate"].loc[VAL_START:VAL_END].index
fc_val = forecasts(val_months, list(models))
acc_val = accuracy(fc_val)
print(f"STAGE 1 - VALIDATION {val_months[0]:%Y-%m} to {val_months[-1]:%Y-%m}, months = {len(val_months)}")
print(acc_val.round(3).to_string(index=False))

model_rows = acc_val[acc_val["forecast"].isin(models)]
chosen = model_rows.sort_values("RMSE")["forecast"].iloc[0]
print(f"\nChosen on validation (lowest RMSE among models): {chosen}")
fc_val.to_csv(out / "validation_forecasts.csv")
acc_val.to_csv(out / "validation_accuracy.csv", index=False)

# ---------- In-sample check: do spread, inflation and Brent help? (data up to 2024-06 only) ----------
full = models["M2 eom rate x share(1-share)"].loc[:VAL_END]
reduced = full[["dy", "y_L1", "dep_scaled"]]
fit_full = sm.OLS(full["dy"], sm.add_constant(full.drop(columns="dy"))).fit()
fit_red = sm.OLS(reduced["dy"], sm.add_constant(reduced.drop(columns="dy"))).fit()
joint = fit_full.f_test("rate_spread = 0, inflation_yoy = 0, log_brent_lag1 = 0")
print(f"\nIN-SAMPLE CHECK {full.index[0]:%Y-%m} to {full.index[-1]:%Y-%m}, n = {len(full)}")
print(f"Joint F-test (spread, inflation, Brent = 0): F = {float(np.squeeze(joint.fvalue)):.2f}, "
      f"p = {float(joint.pvalue):.3f}")
print(f"Full model:    AIC {fit_full.aic:.2f}, BIC {fit_full.bic:.2f}")
print(f"Reduced model: AIC {fit_red.aic:.2f}, BIC {fit_red.bic:.2f}")

# ---------- STAGE 2: test, only for the chosen model and the baselines ----------
test_months = models[chosen].loc[TEST_START:].index
fc_test = forecasts(test_months, [chosen])
acc_test = accuracy(fc_test)
print(f"\nSTAGE 2 - TEST {test_months[0]:%Y-%m} to {test_months[-1]:%Y-%m}, months = {len(test_months)}")
print(acc_test.round(3).to_string(index=False))
fc_test.to_csv(out / "test_forecasts.csv")
acc_test.to_csv(out / "test_accuracy.csv", index=False)

fig, axes = plt.subplots(2, 1, figsize=(11, 8))
axes[0].plot(fc_val.index, fc_val["actual"], color="black", lw=2.5, label="actual")
for col in fc_val.columns.drop(["actual", "seasonal naive"]):
    axes[0].plot(fc_val.index, fc_val[col], lw=1.2, label=col,
                 ls=":" if col == "naive" else "-")
axes[0].set_title("Validation: nowcasts of dollarization, %")
axes[0].legend(fontsize=8)
axes[1].plot(fc_test.index, fc_test["actual"], color="black", lw=2.5, label="actual")
axes[1].plot(fc_test.index, fc_test["naive"], color="grey", ls=":", label="naive")
axes[1].plot(fc_test.index, fc_test[chosen], color="tab:orange", lw=1.8, label=chosen)
axes[1].set_title("Test: chosen model vs naive, %")
axes[1].legend(fontsize=8)
plt.tight_layout()
plt.show()