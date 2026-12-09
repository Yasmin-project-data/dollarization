# %%
import numpy as np
import pandas as pd
import statsmodels.api as sm
import matplotlib.pyplot as plt
from pathlib import Path

proc, out = Path("data/processed"), Path("outputs")
out.mkdir(exist_ok=True)
clean = pd.read_csv(proc / "monthly_clean.csv", parse_dates=["period"], index_col="period")
raw = pd.read_csv(proc / "monthly.csv", parse_dates=["period"], index_col="period")
fxp = pd.read_csv(proc / "fx_purchases.csv", parse_dates=["period"], index_col="period")
START, H, N_BOOT = "2016-01-01", 12, 1000
AMBER, RED_BEHAV = 0.60, 0.44          # decision-rule thresholds, pp per month


def clean_3iqr(s):
    """Same cleaning rule as before: 3 x IQR on monthly change, replaced by interpolation."""
    s = s.copy()
    ch = s.loc[START:].diff()
    q1, q3 = ch.quantile([0.25, 0.75])
    iqr = q3 - q1
    bad = ch[(ch < q1 - 3 * iqr) | (ch > q3 + 3 * iqr)].index
    s.loc[bad] = np.nan
    return s.interpolate(limit_area="inside")


# ---------- 1. Final model, estimated on all available data ----------
eom_clean = np.exp(clean_3iqr(np.log(raw["usd_kzt_eom"])))
purch = fxp["net_usd_purchase_mln_kzt"] / raw["total"].shift(1) * 100   # not cleaned (final model)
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
})
cols = ["y_L1", "dep_scaled", "rate_spread", "inflation_yoy", "log_brent_lag1", "purchases_L1"]
f = d[["dy"] + cols].dropna()
fit = sm.OLS(f["dy"], sm.add_constant(f[cols])).fit()
b = fit.params
resid = fit.resid.values
last = f.index[-1]
print(f"Model estimated on {f.index[0]:%Y-%m} to {last:%Y-%m}, n = {len(f)}")

# Starting point and variables held constant
y0 = raw["dollarization_pct"].loc[last]
p0 = purch.loc[last]
fixed = {"rate_spread": clean["rate_spread"].dropna().iloc[-1],
         "inflation_yoy": clean["inflation_yoy_pct"].dropna().iloc[-1],
         "log_brent_lag1": np.log(clean["brent_usd"].dropna().iloc[-1])}
print(f"Start: dollarization {y0:.2f}% in {last:%Y-%m}; held constant: "
      + ", ".join(f"{k} = {v:.2f}" for k, v in fixed.items()))

# ---------- 2. Scenarios from history ----------
eom = raw["usd_kzt_eom"].loc[START:].dropna()
r12 = np.log(eom / eom.shift(12)).dropna()                  # 12-month change of the tenge, log
fx_q = r12.quantile([0.10, 0.50, 0.90])
fx_scen = {
    "Tenge strengthens (p10)": (np.exp(fx_q[0.10] / 12) - 1) * 100,
    "Baseline (median)": (np.exp(fx_q[0.50] / 12) - 1) * 100,
    "Tenge weakens (p90)": (np.exp(fx_q[0.90] / 12) - 1) * 100,
}

# Stress scenario: the largest one-month weakening of the tenge since 2016, then the baseline
worst_month = (eom.pct_change() * 100).max()
worst_date = (eom.pct_change() * 100).idxmax()
stress_path = np.full(H, fx_scen["Baseline (median)"])
stress_path[0] = worst_month
fx_scen["STRESS: shock in month 1"] = stress_path
print(f"Stress: worst monthly weakening since 2016 = {worst_month:+.1f}% ({worst_date:%Y-%m}), then baseline")
recent = purch.loc[:last].dropna().iloc[-36:]               # last 3 years: current scale of deposits
p_q = recent.quantile([0.10, 0.50, 0.90])
p_scen = {"Low USD buying (p10)": p_q[0.10], "Normal USD buying (p50)": p_q[0.50],
          "High USD buying (p90)": p_q[0.90]}
print("\nExchange-rate scenarios (12-month change of USD/KZT, % -> per month):")
for (name, m), q in zip(list(fx_scen.items())[:3], [0.10, 0.50, 0.90]):
    print(f"  {name}: {(np.exp(fx_q[q]) - 1) * 100:+.1f}% a year -> {m:+.2f}% a month")
print("USD purchase scenarios (% of deposits per month, last 36 months):")
for name, v in p_scen.items():
    print(f"  {name}: {v:.2f}")


# ---------- 3. Simulation ----------
def simulate(dep_m, purch_m, shocks=None):
    """Run the model 12 months ahead; dep_m is one monthly rate or a 12-month path."""
    dep_path = np.full(H, dep_m) if np.isscalar(dep_m) else np.asarray(dep_m)
    y_prev, p_prev = y0, p0
    level, change, behav = [], [], []
    for h in range(H):
        s = y_prev / 100
        dep_s = dep_path[h] * s * (1 - s)
        x = {"const": 1.0, "y_L1": y_prev, "dep_scaled": dep_s, "purchases_L1": p_prev, **fixed}
        dy = sum(b[k] * x[k] for k in b.index) + (0 if shocks is None else shocks[h])
        reval = b["dep_scaled"] * dep_s
        y_prev = y_prev + dy
        level.append(y_prev)
        change.append(dy)
        behav.append(dy - reval)
        p_prev = purch_m
    return np.array(level), np.array(change), np.array(behav)


future = pd.date_range(last + pd.DateOffset(months=1), periods=H, freq="MS")
rng = np.random.default_rng(2026)
rows, paths = [], {}
for fx_name, dep_m in fx_scen.items():
    for p_name, p_m in p_scen.items():
        level, change, behav = simulate(dep_m, p_m)
        sims = np.array([simulate(dep_m, p_m, rng.choice(resid, H))[0] for _ in range(N_BOOT)])
        lo, hi = np.percentile(sims[:, -1], [10, 90])
        amber = int((change > AMBER).sum())
        red = int(((change > AMBER) & (behav > RED_BEHAV)).sum())
        rows.append({"exchange rate": fx_name, "USD buying": p_name,
                     f"dollarization {future[-1]:%Y-%m}, %": level[-1],
                     "80% interval low": lo, "80% interval high": hi,
                     "change over 12 months, pp": level[-1] - y0,
                     "amber months": amber, "red months": red})
        paths[(fx_name, p_name)] = (level, np.percentile(sims, 10, axis=0), np.percentile(sims, 90, axis=0))

res = pd.DataFrame(rows)
print(f"\nSCENARIOS: dollarization in {future[-1]:%Y-%m} (start {y0:.2f}% in {last:%Y-%m})")
print(res.round(2).to_string(index=False))
grid = res.pivot(index="exchange rate", columns="USD buying", values=f"dollarization {future[-1]:%Y-%m}, %")
print("\n3 x 3 grid, %:")
print(grid.loc[list(fx_scen), list(p_scen)].round(2).to_string())
res.to_csv(out / "scenarios.csv", index=False)

# Inputs for the interactive simulator on the website (the browser repeats simulate() with these values)
import json
sim_inputs = {
    "start_period": f"{last:%Y-%m}", "y0": float(y0), "p0": float(p0),
    "coef": {k: float(v) for k, v in b.items()},
    "fixed": {k: float(v) for k, v in fixed.items()},
    "fx_year_pct": {"p10": float((np.exp(fx_q[0.10]) - 1) * 100), "p50": float((np.exp(fx_q[0.50]) - 1) * 100),
                    "p90": float((np.exp(fx_q[0.90]) - 1) * 100)},
    "purch_pct": {"p10": float(p_q[0.10]), "p50": float(p_q[0.50]), "p90": float(p_q[0.90])},
    "stress_month_pct": float(worst_month),
    "resid_sd": float(np.std(resid, ddof=len(b))),
    "thresholds": {"amber": AMBER, "red_behavioural": RED_BEHAV},
    "history": [{"period": f"{t:%Y-%m}", "dollarization_pct": float(v)} for t, v in raw["dollarization_pct"].loc[START:last].items()],
}
(out / "scenario_inputs.json").write_text(json.dumps(sim_inputs, indent=1), encoding="utf-8")

# ---------- 4. Charts ----------
hist = raw["dollarization_pct"].loc[:last].iloc[-36:]
fig, axes = plt.subplots(1, 4, figsize=(20, 5), sharey=True)
colors = {"Low USD buying (p10)": "tab:green", "Normal USD buying (p50)": "tab:blue",
          "High USD buying (p90)": "tab:red"}
for ax, fx_name in zip(axes, fx_scen):
    ax.plot(hist.index, hist, color="black", lw=2, label="actual")
    for p_name in p_scen:
        level, lo, hi = paths[(fx_name, p_name)]
        ax.plot(future, level, color=colors[p_name], lw=1.8, label=p_name)
        if p_name == "Normal USD buying (p50)":
            ax.fill_between(future, lo, hi, color="tab:blue", alpha=0.15, label="80% interval (normal buying)")
    ax.set_title(fx_name)
    ax.tick_params(axis="x", rotation=45)
axes[0].set_ylabel("Dollarization, %")
axes[0].legend(fontsize=8)
fig.suptitle("Scenarios: exchange rate x households' USD buying, 12 months ahead")
plt.tight_layout()
plt.show()