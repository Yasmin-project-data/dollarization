"""Three report figures from result files: history, deposit calculator, exchange-rate methods."""
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd

matplotlib.use("Agg")
out = Path("outputs")
fig_dir = out / "figures"
fig_dir.mkdir(exist_ok=True)
NAVY, BLUE, ORANGE, RED, GREY = "#1F3A5F", "#0072B2", "#E69F00", "#D55E00", "#888888"


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)


# 1. History with train / validation / test
m = pd.read_csv("data/processed/monthly_clean.csv", parse_dates=["period"], index_col="period").loc["2016-01":]
fig, ax = plt.subplots(figsize=(9, 4), dpi=200)
ax.plot(m.index, m["dollarization_pct"], color=BLUE, lw=1.8, label="Dollarization, % (left)")
ax.set_ylabel("Dollarization, %", color=BLUE)
ax2 = ax.twinx()
ax2.plot(m.index, m["usd_kzt_eom"], color=ORANGE, lw=1.4, label="USD/KZT, end of month (right)")
ax2.set_ylabel("USD/KZT", color="#B35900")
for a, b, lab in [("2016-01", "2022-06", "Training"), ("2022-07", "2024-06", "Validation"), ("2024-07", "2026-08", "Test")]:
    ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color={"Training": "#FFFFFF", "Validation": "#DCE6F1", "Test": "#F3E3C3"}[lab], alpha=0.7, zorder=0)
    ax.text(pd.Timestamp(a) + (pd.Timestamp(b) - pd.Timestamp(a)) / 2, ax.get_ylim()[1] * 0.99, lab, ha="center", va="top", fontsize=8.5, color=NAVY, weight="bold")
ax.spines[["top"]].set_visible(False)
ax2.spines[["top"]].set_visible(False)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2)
ax.set_title("Household deposit dollarization and USD/KZT, 2016-2026", loc="left", fontsize=10.5, color=NAVY, weight="bold")
fig.tight_layout()
fig.savefig(fig_dir / "history_dollarization_fx.png", facecolor="white")

# 2. Deposit calculator
c = pd.read_csv(out / "deposit_calculator.csv")
c.columns = ["scenario", "chg", "kzt", "usd", "better", "diff", "kzt_real", "usd_real"]
names = ["Tenge stronger\n(-5.0%)", "Baseline\n(+4.1%)", "Tenge weaker\n(+14.7%)", "Stress, 12-month\nchange (+21.9%)"]
fig, ax = plt.subplots(figsize=(9, 4.2), dpi=200)
x = range(len(c))
w = 0.36
ax.bar([i - w / 2 for i in x], c["kzt"] / 1e3, w, color=BLUE, label="Tenge deposit")
ax.bar([i + w / 2 for i in x], c["usd"] / 1e3, w, color=ORANGE, label="Dollar deposit (in tenge)")
for i, r in c.iterrows():
    ax.text(i - w / 2, r["kzt"] / 1e3 + 6, f"{r['kzt'] / 1e3:,.0f}", ha="center", fontsize=8)
    ax.text(i + w / 2, r["usd"] / 1e3 + 6, f"{r['usd'] / 1e3:,.0f}", ha="center", fontsize=8)
ax.axhline(1000, color=GREY, ls="--", lw=1, label="Amount invested (1,000)")
ax.set_ylim(800, 1300)
ax.set_xticks(list(x))
ax.set_xticklabels(names, fontsize=9)
ax.set_ylabel("After one year, thousand KZT (1 million invested)", color=NAVY, fontsize=8.5)
ax.text(-0.45, 1270, "Break-even: the tenge must weaken by 13.6%", fontsize=9, color=RED, weight="bold")
style(ax)
ax.legend(frameon=False, fontsize=8, loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.16))
ax.set_title("Tenge vs dollar deposit after one year (rates 14.6% and 0.9%)", loc="left", fontsize=10.5, color=NAVY, weight="bold")
fig.tight_layout()
fig.savefig(fig_dir / "deposit_calculator.png", facecolor="white")

# 3. Exchange-rate methods
a = pd.read_csv(out / "fx_backtest_accuracy.csv")
a = a[a["horizon"] == 12]
labels = {"naive": "Naive", "drift12": "12-month\ndrift", "drift60": "60-month\ndrift", "ar1": "AR(1)"}
fig, ax = plt.subplots(figsize=(7, 4), dpi=200)
cols = [BLUE if k == "naive" else RED for k in a["method"]]
ax.bar([labels[k] for k in a["method"]], a["RMSE_pp"], color=cols, width=0.55)
for i, (v, r) in enumerate(zip(a["RMSE_pp"], a["RMSE_ratio_vs_naive"])):
    ax.text(i, v + 0.4, f"{v:.1f}" + ("" if r == 1 else f"  ({r:.2f}x)"), ha="center", fontsize=9)
ax.set_ylabel("RMSE of 12-month USD/KZT change, pp", color=NAVY, fontsize=9)
ax.set_ylim(0, 24)
style(ax)
ax.set_title("No method beats naive (116 rolling origins)", loc="left", fontsize=10.5, color=NAVY, weight="bold")
fig.tight_layout()
fig.savefig(fig_dir / "fx_methods_rmse.png", facecolor="white")
print("saved")
