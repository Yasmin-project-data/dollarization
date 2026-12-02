"""
Collects every number the website shows into one file and writes the evidence ledger.

The estimation scripts write their tables to outputs/ and model/. This script only READS
them (it estimates nothing) and writes:
    model/endterm_artifact.json     the only file the website (src/endterm_app.py) reads
    ledger/evidence_ledger.csv      one row per number: source, date retrieved,
                                    transformation, script, file, where it is used

Run from the project folder, after src/update.py has run the estimation scripts:
    python src/build_artifact.py
"""

import json
import math
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import fx_backtest

OUT = Path("outputs")
PROC = Path("data/processed")
ARTIFACT = Path("model/endterm_artifact.json")
LEDGER = Path("ledger/evidence_ledger.csv")
H = fx_backtest.MAIN_HORIZON

# Original data sources (identifier, publisher). Retrieval dates come from metadata.json.
SOURCES = {
    "deposits": "NBK, household deposits by currency",
    "exchange_rate": "NBK official USD/KZT rate (API)",
    "deposit_rates": "NBK, household deposit interest rates",
    "cpi": "Bureau of National Statistics (Taldau), CPI",
    "oil": "IMF via FRED, Brent crude (POILBREUSDM)",
    "fx_exchange_offices": "NBK, purchase and sale of cash foreign currency by exchange offices",
}


def clean(value):
    """Make values JSON-safe: NaN -> None, numpy types -> Python."""
    if isinstance(value, (np.floating, float)):
        return None if (math.isnan(value) or math.isinf(value)) else float(value)
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    return value


class Ledger:
    """Registry of numbers: each has a value and its provenance."""

    def __init__(self, retrieved):
        self.rows, self.retrieved = {}, retrieved

    def add(self, key, value, unit, label, source, transformation, script, file, used):
        self.rows[key] = {"id": key, "value": clean(value), "unit": unit, "label": label,
                          "source": source, "retrieved": self.retrieved.get(source, "derived"),
                          "transformation": transformation, "script": script, "file": file,
                          "where_used": used}

    def values(self):
        return {k: r["value"] for k, r in self.rows.items()}

    def to_frame(self):
        return pd.DataFrame(self.rows.values())


def git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def records(frame):
    return clean(frame.to_dict(orient="records"))


def main():
    monthly = pd.read_csv(PROC / "monthly.csv")
    metadata = json.loads((PROC / "metadata.json").read_text(encoding="utf-8"))["sources"]
    retrieved = {SOURCES[k]: v["retrieved"] for k, v in metadata.items() if k in SOURCES}
    retrieved[SOURCES["fx_exchange_offices"]] = "TO CONFIRM (team: add the download date)"
    led = Ledger(retrieved)
    src_dep, src_fx, src_rates = SOURCES["deposits"], SOURCES["exchange_rate"], SOURCES["deposit_rates"]
    src_off = SOURCES["fx_exchange_offices"]

    # --- headline: dollarization -------------------------------------------------------
    last, prev = monthly.iloc[-1], monthly.iloc[-2]
    led.add("dollarization_latest", last["dollarization_pct"], "%", "Dollarization, latest month",
            src_dep, "FX deposits / all household deposits x 100", "src/ingest.py",
            "data/processed/monthly.csv", "Home: headline")
    led.add("dollarization_change", last["dollarization_pct"] - prev["dollarization_pct"], "pp",
            "Change vs previous month", src_dep, "difference of two months", "src/ingest.py",
            "data/processed/monthly.csv", "Home: headline")
    period_latest = str(last["period"])

    # --- household: break-even, scenarios, backtest ------------------------------------
    rate, dep_kzt, dep_fx = fx_backtest.read_inputs()
    latest = fx_backtest.latest_forecast(rate, dep_kzt, dep_fx, H)
    fx_file = "outputs/fx_backtest_*.csv"
    led.add("usd_kzt_last", latest["last_rate"], "KZT per USD", "USD/KZT, end of last month",
            src_fx, "end-of-month rate", "src/ingest.py", "data/processed/monthly.csv",
            "Household: calculator")
    led.add("deposit_rate_kzt", latest["deposit_rate_kzt"], "% per year",
            "Average rate on household tenge deposits", src_rates, "none (as published)",
            "src/ingest.py", "data/processed/monthly.csv", "Household: calculator")
    led.add("deposit_rate_fx", latest["deposit_rate_fx"], "% per year",
            "Average rate on household foreign-currency deposits", src_rates, "none (as published)",
            "src/ingest.py", "data/processed/monthly.csv", "Household: calculator")
    led.add("breakeven_change", latest["breakeven_change_pct"], "% over 12 months",
            "Depreciation of the tenge at which both deposits pay the same", src_rates,
            "(1 + rate_kzt) / (1 + rate_fx) - 1", "src/fx_backtest.py", fx_file,
            "Household: break-even")
    for method in fx_backtest.METHODS:
        led.add(f"forecast_{method}_rate", latest[f"{method}_rate"], "KZT per USD",
                f"12-month-ahead USD/KZT, method {method}", src_fx, "see src/fx_backtest.py",
                "src/fx_backtest.py", fx_file, "Household: forecast; prereg/prereg.md")
    for bound in ("lo80", "hi80"):
        led.add(f"forecast_naive_{bound}", latest[f"naive_{bound}_rate"], "KZT per USD",
                f"{'Lower' if bound == 'lo80' else 'Upper'} end of the naive 80% interval, 12 months ahead",
                src_fx, "naive point plus 10th/90th percentile of past 12-month errors",
                "src/fx_backtest.py", fx_file, "Household: forecast; prereg/prereg.md")
    led.add("forecast_origin", latest["origin"], "month", "Month the forecast is made", src_fx,
            "last observed month", "src/fx_backtest.py", fx_file, "Household: forecast")
    led.add("forecast_target", latest["target"], "month", "Month being forecast", src_fx,
            "origin + 12 months", "src/fx_backtest.py", fx_file, "Household: forecast")

    scen = pd.read_csv(OUT / "deposit_calculator.csv")
    scen_rows = {r["scenario"]: r for r in records(scen)}
    p90 = scen_rows["Tenge weakens (p90)"]["tenge change, %"]
    led.add("depreciation_p90", p90, "% over 12 months", "90th percentile of 12-month depreciation since 2016",
            src_fx, "quantile of log changes over 12 months", "src/deposit_calculator.py",
            "outputs/deposit_calculator.csv", "Household: decision rule")
    led.add("depreciation_median", scen_rows["Baseline (median)"]["tenge change, %"], "% over 12 months",
            "Median 12-month depreciation since 2016", src_fx, "quantile", "src/deposit_calculator.py",
            "outputs/deposit_calculator.csv", "Household: scenarios")
    led.add("depreciation_stress", scen_rows["STRESS: shock in month 1"]["tenge change, %"],
            "% over 12 months", "Stress: largest monthly jump in month 1, then median pace", src_fx,
            "worst monthly change + 11 median months", "src/deposit_calculator.py",
            "outputs/deposit_calculator.csv", "Household: scenarios")

    acc = pd.read_csv(OUT / "fx_backtest_accuracy.csv")
    acc12 = acc[acc["horizon"] == H].set_index("method")
    led.add("fx_naive_rmse", acc12.loc["naive", "RMSE_pp"], "pp", "RMSE of the naive 12-month forecast",
            src_fx, "rolling origin, refit each month", "src/fx_backtest.py", fx_file, "Household: forecast record")
    led.add("fx_best_other_ratio", acc12.drop("naive")["RMSE_ratio_vs_naive"].min(), "ratio",
            "Best RMSE ratio of any other method vs naive", src_fx, "rolling origin", "src/fx_backtest.py",
            fx_file, "Household: forecast record")
    led.add("fx_naive_coverage", acc12.loc["naive", "coverage80_pct"], "%",
            "Share of outcomes inside the naive 80% interval", src_fx, "empirical error quantiles",
            "src/fx_backtest.py", fx_file, "Household: forecast record")
    led.add("fx_origins", int(acc12.loc["naive", "n_origins"]), "months", "Number of backtest origins",
            src_fx, "2016-01 to 12 months before the last observation", "src/fx_backtest.py", fx_file,
            "Household: forecast record")

    dec = pd.read_csv(OUT / "fx_backtest_decisions.csv")
    dec12 = dec[dec["horizon"] == H]

    def regret(goal, strategy, col="mean regret, % of principal"):
        return float(dec12[(dec12["household goal"] == goal) & (dec12["strategy"] == strategy)][col].iloc[0])

    for goal in ("tenge", "usd"):
        for strat, tag in (("always tenge deposit", "tenge"), ("always dollar deposit", "usd")):
            led.add(f"regret_mean_{goal}goal_{tag}", regret(goal, strat), "% of amount",
                    f"Mean regret, {goal}-goal household, {strat}", src_rates,
                    "payoff of the better deposit minus payoff chosen", "src/fx_backtest.py",
                    "outputs/fx_backtest_decisions.csv", "Household: decision rule, cost of error")
            led.add(f"regret_worst_{goal}goal_{tag}", regret(goal, strat, "worst regret, % of principal"),
                    "% of amount", f"Worst regret, {goal}-goal household, {strat}", src_rates,
                    "maximum over origins", "src/fx_backtest.py", "outputs/fx_backtest_decisions.csv",
                    "Household: decision rule, cost of error")

    forecasts = pd.read_csv(OUT / "fx_backtest_forecasts.csv")
    f12 = forecasts[forecasts["horizon"] == H]
    tenge_wins = float((f12["kzt_growth"] > f12["usd_deposit_rate_growth"] * np.exp(f12["actual"])).mean() * 100)
    led.add("tenge_won_share", tenge_wins, "% of 12-month windows",
            "Share of 12-month windows in which the tenge deposit beat the dollar deposit", src_rates,
            "compare payoffs, origins 2016-01 to 2025-08", "src/fx_backtest.py", fx_file,
            "Household: evidence; Home")
    bp = pd.read_csv(OUT / "fx_backtest_by_period.csv")
    bp12 = bp[(bp["horizon"] == H) & (bp["method"] == "tenge deposit won, % of origins")]
    wins_by_period = {r["period"]: r["RMSE_ratio_vs_naive"] for r in records(bp12)}

    # --- treasury view ------------------------------------------------------------------
    rule = json.loads(Path("model/decision_rule.json").read_text(encoding="utf-8"))
    led.add("threshold_pp", rule["threshold_pp"], "pp", "Treasury signal threshold (90th percentile of monthly change)",
            src_dep, "quantile of monthly changes, 2016-01 to 2024-06", "src/decision_rule.py",
            "model/decision_rule.json", "Treasury: rule")
    led.add("threshold_const_pp", rule["threshold_const_pp"], "pp", "Threshold at a constant exchange rate",
            src_dep, "quantile", "src/decision_rule.py", "model/decision_rule.json", "Treasury: rule")
    led.add("treasury_signal", rule["latest"]["signal"], "colour", "Signal for the latest month", src_dep,
            "rule applied to the latest change", "src/decision_rule.py", "model/decision_rule.json", "Home; Treasury")
    bt_acc = pd.read_csv(OUT / "backtest_accuracy.csv").set_index("forecast")
    bt_fc = pd.read_csv(OUT / "backtest_forecasts.csv")
    covered = float(((bt_fc["actual"] >= bt_fc["lo80"]) & (bt_fc["actual"] <= bt_fc["hi80"])).mean() * 100)
    led.add("nowcast_rmse_ratio", bt_acc.loc["model", "RMSE ratio"], "ratio",
            "Dollarization nowcast: RMSE vs naive, rolling origin", src_dep, "rolling origin 2019-2026",
            "src/backtest.py", "outputs/backtest_accuracy.csv", "Treasury: record; Model")
    led.add("nowcast_dm_p", bt_acc.loc["model", "DM p (squared)"], "p-value",
            "Dollarization nowcast: Diebold-Mariano p vs naive", src_dep, "DM test on squared errors",
            "src/backtest.py", "outputs/backtest_accuracy.csv", "Treasury: record; Model")
    led.add("nowcast_months", len(bt_fc), "months", "Months in the dollarization backtest", src_dep,
            "count", "src/backtest.py", "outputs/backtest_forecasts.csv", "Treasury: record")
    led.add("nowcast_coverage80", covered, "%", "Share of outcomes inside the 80% interval", src_dep,
            "empirical", "src/backtest.py", "outputs/backtest_forecasts.csv", "Treasury: record")

    # --- model tables --------------------------------------------------------------------
    # The final model is "A, purchases not cleaned" (confirmed by the team on 2026-12-02): its coefficients
    # are in chosen_model_ols_vs_gls.csv, its residual tests in autocorr_diagnostics.csv and its test-period
    # accuracy in autocorr_test.csv, all written by src/revision_autocorr.py. The scripts
    # revision_lags_final.py, revision_diagnostics_final.py and revision_final_choice.py describe the
    # variant with CLEANED purchases and are not used for the final model.
    final_name = "A, purchases not cleaned"
    coef = pd.read_csv(OUT / "chosen_model_ols_vs_gls.csv").rename(columns={"Unnamed: 0": "term"})
    diag = pd.read_csv(OUT / "autocorr_diagnostics.csv")
    final_diag = diag[diag["model"] == final_name].iloc[0]
    med = pd.read_csv(OUT / "mediation_purchases.csv")
    final_test = pd.read_csv(OUT / "autocorr_test.csv")
    ft = final_test.set_index("forecast")
    outliers = pd.read_csv(OUT / "outlier_log.csv")
    stationarity = pd.read_csv(OUT / "stationarity_tests.csv")
    resid_tests = [("Ljung-Box (4 lags)", final_diag["Ljung-Box(4) p"], "final_model_lb4_p"),
                   ("Ljung-Box (12 lags)", final_diag["Ljung-Box(12) p"], "final_model_lb12_p"),
                   ("Jarque-Bera", final_diag["Jarque-Bera p"], "final_model_jb_p")]
    for label, p_value, key in resid_tests:
        led.add(key, p_value, "p-value", f"Final model residual test: {label}", src_dep,
                "test of the residuals of the model with purchases not cleaned", "src/revision_autocorr.py",
                "outputs/autocorr_diagnostics.csv", "Model: diagnostics; Home: limits")
    led.add("final_model_rmse_ratio", ft.loc[final_name, "RMSE ratio vs naive"], "ratio",
            "Final model: test-period RMSE vs naive", src_dep, "validation/test split fixed in advance",
            "src/revision_autocorr.py", "outputs/autocorr_test.csv", "Model: accuracy")
    led.add("final_model_dm_p", ft.loc[final_name, "DM p"], "p-value",
            "Final model: Diebold-Mariano p vs naive on the test period", src_dep, "DM test on squared errors",
            "src/revision_autocorr.py", "outputs/autocorr_test.csv", "Model: accuracy")
    failed = [label for label, p_value, _ in resid_tests if p_value < 0.05]
    sig_indirect = [r["variable"] for r in records(med) if r.get("significant indirect") in (True, "True")]

    flags = []
    if bt_acc.loc["model", "DM p (squared)"] > 0.05:
        flags.append(f"The dollarization nowcast is lower in error than the naive forecast but not significantly "
                     f"(Diebold-Mariano p = {bt_acc.loc['model', 'DM p (squared)']:.2f}).")
    if acc12.drop("naive")["RMSE_ratio_vs_naive"].min() > 1:
        flags.append("No exchange-rate method beat the naive 'no change' forecast at 12 months "
                     f"(best ratio {acc12.drop('naive')['RMSE_ratio_vs_naive'].min():.2f}).")
    if failed:
        flags.append("Residual tests of the final model failed at 5%: " + ", ".join(failed) + ".")
    by_year = pd.read_csv(OUT / "backtest_by_year.csv")
    worse = by_year[by_year["RMSE ratio vs naive"] > 1]
    if len(worse):
        flags.append("The nowcast was worse than naive in " + ", ".join(str(int(m)) for m in worse["month"]) + ".")

    artifact = {
        "meta": {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "git_commit": git_commit(), "data_last_month": period_latest,
                 "sources": {SOURCES[k]: {"retrieved": retrieved.get(SOURCES[k])} for k in SOURCES},
                 "note": "Every number in 'numbers' has a row in ledger/evidence_ledger.csv."},
        "numbers": led.values(),
        "decision": json.loads(Path("docs/decision.json").read_text(encoding="utf-8")),
        "household": {
            "defaults": {"amount_kzt": 1_000_000, "months": H},
            "scenario_table": records(scen),
            "history": records(pd.read_csv(OUT / "deposit_history.csv")[
                ["period", "KZT deposit, %", "USD deposit in tenge, %", "tenge weakening over the year, %", "winner"]]),
            "accuracy": records(acc12.reset_index()),
            "accuracy_all_horizons": records(acc),
            "decisions": records(dec12),
            "tenge_won_by_period": wins_by_period,
        },
        "treasury": {"rule": {k: rule[k] for k in ("percentile", "threshold_pp", "threshold_const_pp",
                                                     "chosen_on", "holdout_period", "latest", "actions",
                                                     "estimation_counts", "holdout_counts")},
                     "scenarios": records(pd.read_csv(OUT / "scenarios.csv")),
                     "nowcast_accuracy": records(bt_acc.reset_index()),
                     "nowcast_by_year": records(by_year)},
        "model": {"final_model": final_name, "coefficients": records(coef),
                  "diagnostics_candidates": records(diag), "final_model_test": records(final_test),
                  "mediation": records(med), "significant_indirect": sig_indirect,
                  "stationarity": records(stationarity)},
        "data": {"outliers": records(outliers),
                 "cleaning_rule": "Monthly change beyond Q1 - 3*IQR or Q3 + 3*IQR from 2016-01 is replaced by linear interpolation."},
        "flags": flags,
    }
    ARTIFACT.parent.mkdir(exist_ok=True)
    ARTIFACT.write_text(json.dumps(clean(artifact), indent=1, ensure_ascii=False), encoding="utf-8")
    LEDGER.parent.mkdir(exist_ok=True)
    led.to_frame().to_csv(LEDGER, index=False, encoding="utf-8")
    print(f"Artifact -> {ARTIFACT} ({len(led.rows)} numbers in the ledger -> {LEDGER})")
    for flag in flags:
        print(" -", flag)


if __name__ == "__main__":
    main()
