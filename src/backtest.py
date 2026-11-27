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
START, EVAL_START = "2016-01-01", "2019-01-01"
W_MAIN, WEIGHTS = 3, [1, 2, 3, 5]      # asymmetric loss: missing a rise costs W times more


def clean_3iqr(s):
    """Same cleaning rule as before: 3 x IQR on monthly change, replaced by interpolation."""
    s = s.copy()
    ch = s.loc[START:].diff()
    q1, q3 = ch.quantile([0.25, 0.75])
    iqr = q3 - q1
    bad = ch[(ch < q1 - 3 * iqr) | (ch > q3 + 3 * iqr)].index
    s.loc[bad] = np.nan
    return s.interpolate(limit_area="inside")


purch = fxp["net_usd_purchase_mln_kzt"] / raw["total"].shift(1) * 100   # final model: not cleaned
cols = ["y_L1", "dep_scaled", "rate_spread", "inflation_yoy", "log_brent_lag1", "purchases_L1"]


def build(src, eom):
    """Final model variables from a data source (cleaned for training, raw for real-time inputs)."""
    y = src["dollarization_pct"].loc[START:]
    s_prev = y.shift(1) / 100
    return pd.DataFrame({
        "dy": y.diff(),
        "y_L1": y.shift(1),
        "dep_scaled": (eom.pct_change() * 100).loc[START:] * s_prev * (1 - s_prev),
        "rate_spread": src["rate_spread"].loc[START:],
        "inflation_yoy": src["inflation_yoy_pct"].loc[START:],
        "log_brent_lag1": np.log(src["brent_usd"]).shift(1).loc[START:],
        "purchases_L1": purch.shift(1).loc[START:],
    })


d_train = build(clean, np.exp(clean_3iqr(np.log(raw["usd_kzt_eom"]))))[["dy"] + cols].dropna()
d_input = build(raw, raw["usd_kzt_eom"])[cols].dropna()     # what an analyst actually saw that month
actual = raw["dollarization_pct"]

# ---------- 1. Rolling-origin backtest ----------
months = d_input.loc[EVAL_START:].index.intersection(actual.dropna().index)
rows = []
for t in months:
    prev = t - pd.DateOffset(months=1)
    train = d_train.loc[:prev]
    fit = sm.OLS(train["dy"], sm.add_constant(train[cols])).fit()
    x_t = sm.add_constant(d_input[cols], has_constant="add").loc[[t]]
    point = actual.loc[prev] + float((x_t.values @ fit.params.values)[0])
    q = np.percentile(fit.resid, [2.5, 10, 90, 97.5])
    rows.append({"month": t, "actual": actual.loc[t], "model": point,
                 "naive": actual.loc[prev], "seasonal naive": actual.shift(12).loc[t],
                 "lo95": point + q[0], "lo80": point + q[1], "hi80": point + q[2], "hi95": point + q[3]})
bt = pd.DataFrame(rows).set_index("month")
print(f"ROLLING-ORIGIN BACKTEST {bt.index[0]:%Y-%m} to {bt.index[-1]:%Y-%m}, months = {len(bt)}")


def asym_loss(e, w):
    """e = actual - forecast; e > 0 means the forecast missed a rise (costly for the treasury)."""
    return np.where(e > 0, w * e, -e)


def dm_p(loss_m, loss_b):
    dlt = loss_m - loss_b
    n = len(dlt)
    dm = dlt.mean() / np.sqrt(dlt.var(ddof=1) / n) * np.sqrt((n - 1) / n)
    return 2 * stats.t.sf(abs(dm), df=n - 1)


e_rw = bt["actual"] - bt["naive"]
res = []
for col in ["model", "naive", "seasonal naive"]:
    e = bt["actual"] - bt[col]
    rmse, mae = np.sqrt((e ** 2).mean()), e.abs().mean()
    al = asym_loss(e, W_MAIN).mean()
    res.append({"forecast": col, "RMSE": rmse, "MAE": mae, f"asym loss (w={W_MAIN})": al,
                "RMSE ratio": rmse / np.sqrt((e_rw ** 2).mean()),
                "MAE ratio": mae / e_rw.abs().mean(),
                "asym ratio": al / asym_loss(e_rw, W_MAIN).mean(),
                "better months": int((e.abs() < e_rw.abs()).sum()) if col != "naive" else np.nan,
                "DM p (squared)": dm_p(e ** 2, e_rw ** 2) if col != "naive" else np.nan,
                "DM p (asym)": dm_p(asym_loss(e, W_MAIN), asym_loss(e_rw, W_MAIN)) if col != "naive" else np.nan})
res = pd.DataFrame(res)
print(res.round(3).to_string(index=False))

# ---------- 2. Stability by year ----------
by_year = bt.groupby(bt.index.year).apply(lambda g: pd.Series({
    "months": len(g),
    "RMSE ratio vs naive": np.sqrt(((g["actual"] - g["model"]) ** 2).mean())
                           / np.sqrt(((g["actual"] - g["naive"]) ** 2).mean()),
    "better months": int(((g["actual"] - g["model"]).abs() < (g["actual"] - g["naive"]).abs()).sum()),
}))
print("\nBy year (ratio < 1 = model better):")
print(by_year.round(3).to_string())

# ---------- 3. Interval coverage ----------
cov80 = ((bt["actual"] >= bt["lo80"]) & (bt["actual"] <= bt["hi80"])).mean() * 100
cov95 = ((bt["actual"] >= bt["lo95"]) & (bt["actual"] <= bt["hi95"])).mean() * 100
print(f"\nINTERVAL COVERAGE: 80% interval contains the actual value in {cov80:.0f}% of months; "
      f"95% interval in {cov95:.0f}%")
print(f"Average width: 80% interval {(bt['hi80'] - bt['lo80']).mean():.2f} pp, "
      f"95% interval {(bt['hi95'] - bt['lo95']).mean():.2f} pp")

# ---------- 4. Asymmetric loss: sensitivity to the weight ----------
sens = pd.DataFrame([{"weight on missed rise": w,
                      "model / naive loss": asym_loss(bt["actual"] - bt["model"], w).mean()
                                            / asym_loss(e_rw, w).mean()} for w in WEIGHTS])
under = ((bt["actual"] - bt["model"]) > 0).mean() * 100
print(f"\nASYMMETRIC LOSS (ratio < 1 = model cheaper than naive); model under-forecasts in {under:.0f}% of months")
print(sens.round(3).to_string(index=False))

bt.to_csv(out / "backtest_forecasts.csv")
res.to_csv(out / "backtest_accuracy.csv", index=False)
by_year.to_csv(out / "backtest_by_year.csv")

# ---------- 5. Charts ----------
fig, axes = plt.subplots(2, 1, figsize=(12, 8))
axes[0].fill_between(bt.index, bt["lo95"], bt["hi95"], color="tab:orange", alpha=0.12, label="95% interval")
axes[0].fill_between(bt.index, bt["lo80"], bt["hi80"], color="tab:orange", alpha=0.25, label="80% interval")
axes[0].plot(bt.index, bt["actual"], color="black", lw=2, label="actual")
axes[0].plot(bt.index, bt["model"], color="tab:orange", lw=1.2, label="model")
axes[0].set_title("Rolling-origin backtest: one-month-ahead nowcasts with intervals, %")
axes[0].legend(fontsize=8)
axes[1].bar(by_year.index.astype(str), by_year["RMSE ratio vs naive"],
            color=np.where(by_year["RMSE ratio vs naive"] < 1, "tab:blue", "tab:red"))
axes[1].axhline(1, color="grey", lw=0.8)
axes[1].set_title("RMSE ratio vs naive by year (blue: model better, red: naive better)")
plt.tight_layout()
plt.show()