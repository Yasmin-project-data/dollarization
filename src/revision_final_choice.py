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
    d[f"purchases_L{k}"] = purch.shift(k).loc[START:]
months = pd.get_dummies(d.index.month, prefix="m", drop_first=True, dtype=float)
months.index = d.index
month_cols = list(months.columns)
d = pd.concat([d, months], axis=1)

base_x = ["y_L1", "dep_scaled", "rate_spread", "inflation_yoy", "log_brent_lag1"]
models = {
    "A simple (BIC choice)": base_x + ["purchases_L1"],
    "B seasonal, 3 purchase lags (AIC choice)": base_x + ["purchases_L1", "purchases_L2", "purchases_L3"] + month_cols,
}
actual = raw["dollarization_pct"]


def nowcast(cols, months_list):
    """One-month-ahead nowcasts, re-estimated each month on data before that month."""
    eq = d[["dy"] + cols].dropna()
    preds = {}
    for t in months_list:
        prev = t - pd.DateOffset(months=1)
        train = eq.loc[:prev]
        fit = sm.OLS(train["dy"], sm.add_constant(train[cols])).fit()
        x_t = sm.add_constant(eq[cols], has_constant="add").loc[[t]]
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


def forecasts(months_list, names):
    fc = pd.DataFrame({"actual": actual.loc[months_list],
                       "naive": actual.shift(1).loc[months_list]}, index=months_list)
    for name in names:
        fc[name] = nowcast(models[name], months_list)
    return fc


# ---------- Validation: choose between A and B ----------
val_months = d.loc[VAL_START:VAL_END].index
fc_val = forecasts(val_months, list(models))
acc_val = accuracy(fc_val)
chosen = acc_val[acc_val["forecast"].isin(models)].sort_values("RMSE")["forecast"].iloc[0]
print(f"VALIDATION {val_months[0]:%Y-%m} to {val_months[-1]:%Y-%m}, months = {len(val_months)}")
print(acc_val.round(3).to_string(index=False))
print(f"Chosen on validation: {chosen}")

# ---------- Test: only the chosen model ----------
test_months = d[["dy"] + models[chosen]].dropna().loc[TEST_START:].index
fc_test = forecasts(test_months, [chosen])
acc_test = accuracy(fc_test)
print(f"\nTEST {test_months[0]:%Y-%m} to {test_months[-1]:%Y-%m}, months = {len(test_months)}")
print(acc_test.round(3).to_string(index=False))

acc_val.to_csv(out / "final_choice_validation.csv", index=False)
acc_test.to_csv(out / "final_choice_test.csv", index=False)
fc_test.to_csv(out / "final_choice_test_forecasts.csv")

fig, axes = plt.subplots(2, 1, figsize=(11, 8))
axes[0].plot(fc_val.index, fc_val["actual"], color="black", lw=2.5, label="actual")
axes[0].plot(fc_val.index, fc_val["naive"], color="grey", ls=":", label="naive")
for name in models:
    axes[0].plot(fc_val.index, fc_val[name], lw=1.3, label=name)
axes[0].set_title("Validation: A vs B, %")
axes[0].legend(fontsize=8)
axes[1].plot(fc_test.index, fc_test["actual"], color="black", lw=2.5, label="actual")
axes[1].plot(fc_test.index, fc_test["naive"], color="grey", ls=":", label="naive")
axes[1].plot(fc_test.index, fc_test[chosen], color="tab:orange", lw=1.8, label=chosen)
axes[1].set_title("Test: chosen model vs naive, %")
axes[1].legend(fontsize=8)
plt.tight_layout()
plt.show()