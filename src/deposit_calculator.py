# %%
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

proc, out = Path("data/processed"), Path("outputs")
out.mkdir(exist_ok=True)
raw = pd.read_csv(proc / "monthly.csv", parse_dates=["period"], index_col="period").loc["2016-01-01":]
AMOUNT = 1_000_000   # tenge

r_kzt = raw["rate_kzt"] / 100          # average rate on tenge deposits, annual
r_fx = raw["rate_fx"] / 100            # average rate on FX deposits, annual
e = raw["usd_kzt_eom"]                 # end-of-month USD/KZT
infl = raw["inflation_yoy_pct"] / 100

# ---------- 1. History: a one-year deposit opened in each month ----------
fx12 = e.shift(-12) / e - 1            # change of USD/KZT over the following 12 months
hist = pd.DataFrame({
    "KZT deposit, %": r_kzt * 100,
    "USD deposit in tenge, %": ((1 + r_fx) * (1 + fx12) - 1) * 100,
    "tenge weakening over the year, %": fx12 * 100,
    "inflation over the year, %": infl.shift(-12) * 100,
}).dropna()
hist["KZT real, %"] = ((1 + hist["KZT deposit, %"] / 100) / (1 + hist["inflation over the year, %"] / 100) - 1) * 100
hist["USD real, %"] = ((1 + hist["USD deposit in tenge, %"] / 100) / (1 + hist["inflation over the year, %"] / 100) - 1) * 100
hist["winner"] = np.where(hist["KZT deposit, %"] >= hist["USD deposit in tenge, %"], "KZT", "USD")

n = len(hist)
kzt_share = (hist["winner"] == "KZT").mean() * 100
print(f"HISTORY: one-year deposits opened {hist.index[0]:%Y-%m} to {hist.index[-1]:%Y-%m}, n = {n}")
print(f"Tenge deposit won in {kzt_share:.0f}% of months, USD deposit in {100 - kzt_share:.0f}%")
summary = pd.DataFrame({
    "average nominal, %": [hist["KZT deposit, %"].mean(), hist["USD deposit in tenge, %"].mean()],
    "average real, %": [hist["KZT real, %"].mean(), hist["USD real, %"].mean()],
    "worst year nominal, %": [hist["KZT deposit, %"].min(), hist["USD deposit in tenge, %"].min()],
    "best year nominal, %": [hist["KZT deposit, %"].max(), hist["USD deposit in tenge, %"].max()],
    "real return below 0, % of months": [(hist["KZT real, %"] < 0).mean() * 100, (hist["USD real, %"] < 0).mean() * 100],
}, index=["Tenge deposit", "USD deposit"])
print(summary.round(1).to_string())
by_year = hist.groupby(hist.index.year)["winner"].apply(lambda w: (w == "KZT").mean() * 100)
print("\nShare of months the tenge deposit won, by year of opening, %:")
print(by_year.round(0).to_string())

# ---------- 2. Break-even now ----------
last = raw[["rate_kzt", "rate_fx"]].dropna().index[-1]
rk, rf = r_kzt.loc[last], r_fx.loc[last]
breakeven = ((1 + rk) / (1 + rf) - 1) * 100
freq = (fx12.dropna() * 100 > breakeven).mean() * 100
print(f"\nNOW ({last:%Y-%m}): tenge deposit {rk * 100:.1f}%, USD deposit {rf * 100:.1f}%")
print(f"Break-even: the USD deposit wins only if the tenge weakens by more than {breakeven:.1f}% in a year")
print(f"Since 2016 the tenge weakened by more than that in {freq:.0f}% of 12-month periods")

# ---------- 3. Calculator under the exchange-rate scenarios ----------
r12 = np.log(e / e.shift(12)).dropna()
q = r12.quantile([0.10, 0.50, 0.90])
base_m = np.exp(q[0.50] / 12) - 1
worst_m = e.pct_change().max()
scen = {
    "Tenge strengthens (p10)": np.exp(q[0.10]) - 1,
    "Baseline (median)": np.exp(q[0.50]) - 1,
    "Tenge weakens (p90)": np.exp(q[0.90]) - 1,
    "STRESS: shock in month 1": (1 + worst_m) * (1 + base_m) ** 11 - 1,
}
infl_next = infl.dropna().iloc[-1]
rows = []
for name, ch in scen.items():
    kzt_end = AMOUNT * (1 + rk)
    usd_end = AMOUNT * (1 + rf) * (1 + ch)
    rows.append({"scenario": name, "tenge change, %": ch * 100,
                 "tenge deposit, KZT": kzt_end, "USD deposit, KZT": usd_end,
                 "better": "tenge" if kzt_end >= usd_end else "USD",
                 "difference, KZT": abs(kzt_end - usd_end),
                 "tenge deposit real, KZT": kzt_end / (1 + infl_next),
                 "USD deposit real, KZT": usd_end / (1 + infl_next)})
calc = pd.DataFrame(rows)
print(f"\nCALCULATOR: {AMOUNT:,.0f} tenge for one year; real values use inflation {infl_next * 100:.1f}%")
print(calc.round(0).to_string(index=False))

hist.to_csv(out / "deposit_history.csv")
calc.to_csv(out / "deposit_calculator.csv", index=False)

# ---------- 4. Charts ----------
fig, axes = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
axes[0].plot(hist.index, hist["KZT deposit, %"], label="tenge deposit")
axes[0].plot(hist.index, hist["USD deposit in tenge, %"], label="USD deposit, in tenge")
axes[0].axhline(0, color="grey", lw=0.8)
axes[0].set_title("Return over the next 12 months for a deposit opened in each month, %")
axes[0].legend()
diff = hist["KZT deposit, %"] - hist["USD deposit in tenge, %"]
axes[1].bar(hist.index, diff, width=25, color=np.where(diff >= 0, "tab:blue", "tab:orange"))
axes[1].axhline(0, color="grey", lw=0.8)
axes[1].set_title("Tenge deposit minus USD deposit, pp (blue: tenge won, orange: USD won)")
plt.tight_layout()
plt.show()