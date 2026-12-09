"""
One command from raw data to the numbers on the website.

    python src/update.py            run every stage, then the checks
    python src/update.py --fast     skip the slow first-term stages (robustness, VAR, tables)
    python src/update.py --list     print the stages and stop

The order matters and is the reason this file exists. Before it, the scripts had to be run
by hand in a remembered order, two of them wrote to the same files (the last one won) and
the cleaning step could not be rebuilt from scratch.

Stages (each is a script that is run from the project folder):
    first term (the original model, tests, VAR, decision rule)
    cleaning and the new variable (households' net USD purchases)
    final model, validation, mediation, scenarios, calculator, backtests
    artifact and ledger (src/build_artifact.py), then the checks

Matplotlib runs without windows (MPLBACKEND=Agg) so no script waits for a plot.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

PY = sys.executable

# (name, script, belongs to the first term)
STAGES = [
    ("ingest raw data", "src/ingest.py", False),
    ("first-term model", "src/model.py", True),
    ("robustness checks", "src/robustness.py", True),
    ("VAR feedback", "src/feedback.py", True),
    ("treasury decision rule", "src/decision_rule.py", True),
    ("first-term report tables", "src/report_tables.py", True),
    ("clean outliers", "src/clean_data.py", False),
    ("households' USD purchases", "src/build_fx_purchases.py", False),
    ("M2 and end-of-month rate", "src/revision_m2.py", False),
    ("validation", "src/revision_validation.py", False),
    ("mediation through purchases", "src/revision_mediation.py", False),
    ("final model choice", "src/revision_final_choice.py", False),
    ("autocorrelation", "src/revision_autocorr.py", False),
    # revision_lags_final.py must run BEFORE revision_diagnostics_final.py: both write
    # outputs/final_model_*.csv. Those files (and revision_final_choice.py) describe the variant with CLEANED
    # purchases, a candidate. The FINAL model (purchases not cleaned, confirmed 2026-12-02) is the one in
    # revision_autocorr.py (outputs/autocorr_*.csv, chosen_model_ols_vs_gls.csv), backtest.py and scenarios.py.
    ("final lag grid", "src/revision_lags_final.py", False),
    ("final model diagnostics", "src/revision_diagnostics_final.py", False),
    ("dollarization scenarios", "src/scenarios.py", False),
    ("deposit calculator", "src/deposit_calculator.py", False),
    ("dollarization backtest", "src/backtest.py", False),
    ("exchange-rate backtest (12 months)", "src/fx_backtest.py", False),
    ("artifact and ledger", "src/build_artifact.py", False),
    ("static website (docs/)", "src/build_site.py", False),
]
CHECKS = [
    ("endterm checks", "src/check_endterm.py"),
    ("first-term checks", "src/check.py"),
]


def run(name, script, env):
    start = time.time()
    result = subprocess.run([PY, script], env=env)
    seconds = time.time() - start
    status = "ok" if result.returncode == 0 else "FAILED"
    print(f"    -> {status} ({seconds:.0f} s)\n", flush=True)
    return result.returncode == 0


def main(argv):
    fast = "--fast" in argv
    stages = [s for s in STAGES if not (fast and s[2])]
    if "--list" in argv:
        for number, (name, script, _) in enumerate(stages, 1):
            print(f"{number:>2}. {name:<38} {script}")
        return 0
    os.chdir(Path(__file__).resolve().parents[1])
    sys.path.insert(0, "src")
    env = dict(os.environ, MPLBACKEND="Agg", PYTHONIOENCODING="utf-8")
    total = len(stages) + len(CHECKS)
    began = time.time()
    for number, (name, script, _) in enumerate(stages, 1):
        print(f"[{number}/{total}] {name}: python {script}", flush=True)
        if not run(name, script, env):
            print(f"Stopped: stage '{name}' failed. Read the message above.")
            return 1
    for offset, (name, script) in enumerate(CHECKS, len(stages) + 1):
        if fast and script == "src/check.py":
            continue
        print(f"[{offset}/{total}] {name}: python {script}", flush=True)
        if not run(name, script, env):
            print(f"Stopped: '{name}' failed.")
            return 1
    print(f"All stages and checks passed in {time.time() - began:.0f} s.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
