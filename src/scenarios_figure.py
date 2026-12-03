"""Figure for the report: dollarization in 2027-08 by scenario (from outputs/scenarios.csv)."""
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd

matplotlib.use("Agg")
out = Path("outputs")
sc = pd.read_csv(out / "scenarios.csv")
sc.columns = ["fx", "buy", "mid", "lo", "hi", "chg", "amber", "red"]
START = 19.17  # actual level, August 2026 (report section 8)
NAVY = "#1F3A5F"
colors = {"Low": "#0072B2", "Normal": "#E69F00", "High": "#D55E00"}
fx_order = list(dict.fromkeys(sc["fx"]))
names = {"Tenge strengthens (p10)": "Tenge stronger\n(-5.0%)", "Baseline (median)": "Baseline\n(+4.1%)",
         "Tenge weakens (p90)": "Tenge weaker\n(+14.7%)", "STRESS: shock in month 1": "Stress: one-month\nshock (+17.6%)"}

fig, ax = plt.subplots(figsize=(9, 4.6), dpi=200)
for i, fx in enumerate(fx_order):
    sub = sc[sc["fx"] == fx].reset_index(drop=True)
    for j, r in sub.iterrows():
        x = i + (j - 1) * 0.22
        lvl = r["buy"].split()[0]
        ax.plot([x, x], [r["lo"], r["hi"]], color=colors[lvl], lw=5, alpha=0.25, solid_capstyle="round")
        ax.plot(x, r["mid"], "o", color=colors[lvl], ms=8, label=f"{lvl} USD buying" if i == 0 else None)
        ax.text(x, r["mid"] + 0.28, f"{r['mid']:.1f}", ha="center", fontsize=7.5, color="#222")
    if "STRESS" in fx:
        ax.text(i, 12.5, "amber signal", ha="center", fontsize=8, color="#B35900", weight="bold")
ax.axhline(START, color=NAVY, ls="--", lw=1)
ax.text(1.5, START + 0.2, f"Aug 2026 actual: {START}%", ha="center", fontsize=8, color=NAVY)
ax.axvline(2.5, color="#999", lw=0.8)
ax.set_xticks(range(len(fx_order)))
ax.set_xticklabels([names[f] for f in fx_order], fontsize=9)
ax.set_ylabel("Dollarization in Aug 2027, %", color=NAVY)
ax.set_ylim(12, 24)
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", alpha=0.25)
ax.legend(frameon=False, fontsize=8, loc="upper left")
ax.set_title("Dollarization 12 months ahead: dot = model, bar = 80% interval", loc="left",
             fontsize=10.5, color=NAVY, weight="bold")
fig.tight_layout()
(out / "figures").mkdir(exist_ok=True)
fig.savefig(out / "figures" / "scenarios_12m.png", facecolor="white")
print("saved")
