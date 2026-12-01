"""
Rolling-origin backtest of the 12-month USD/KZT forecast behind the household decision
"tenge deposit or dollar deposit?".

Decision (see DECISIONS.md): a household chooses the currency of a deposit for h months.
The forecast that matters is the change of USD/KZT over those h months, so the backtest
is run at that horizon, not at the convenient one-month horizon.

Methods (all refitted at every origin, using only data up to the origin month):
    naive        the rate stays where it is (random walk)
    drift12      the average monthly change of the last 12 months continues
    drift60      the average monthly change of the last 60 months continues
    ar1          AR(1) with a constant on monthly log changes, last 120 months

Nothing after the cut-off month is used: forecast_change(series, cutoff, h, method)
takes the series and a cut-off, and is tested to give the same answer when values after
the cut-off are changed (tests/test_endterm.py).

Interval: 80% from the empirical quantiles of the method's own past h-month errors that
were already known at the origin (origin s with s + h <= cutoff).

Loss of a wrong decision (household regret, per 100 tenge or 100 USD of principal):
    tenge-goal household  regret measured in tenge
    dollar-goal household regret measured in USD
A decision is "dollar deposit" when the forecast payoff of the dollar deposit is higher.
Rates are the NBK average rates on all household deposits (not a bank's offer): no
spreads, no tax.

Reads:  data/processed/monthly.csv
Writes: outputs/fx_backtest_forecasts.csv, fx_backtest_accuracy.csv,
        fx_backtest_decisions.csv, fx_backtest_by_period.csv

Run from the project folder:
    python src/fx_backtest.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

PROC = Path("data/processed")
OUT = Path("outputs")

HORIZONS = (3, 6, 12)
MAIN_HORIZON = 12
FIRST_ORIGIN = pd.Period("2016-01", freq="M")   # after the August 2015 float
MIN_ERRORS_FOR_INTERVAL = 24
METHODS = ["naive", "drift12", "drift60", "ar1"]
PERIODS = [("2016-2019", "2016-01", "2019-12"), ("2020-2021", "2020-01", "2021-12"),
           ("2022-2023", "2022-01", "2023-12"), ("2024-2026", "2024-01", "2026-12")]


def read_inputs():
    """Monthly end-of-month USD/KZT and the average household deposit rates (raw)."""
    monthly = pd.read_csv(PROC / "monthly.csv")
    monthly["period"] = pd.PeriodIndex(monthly["period"], freq="M")
    monthly = monthly.set_index("period")
    return monthly["usd_kzt_eom"], monthly["rate_kzt"], monthly["rate_fx"]


def forecast_change(rate, cutoff, h, method):
    """Forecast of log(S[t+h] / S[t]) made at the cut-off month t, using only data <= t."""
    log_rate = np.log(rate.loc[:cutoff].dropna())
    change = log_rate.diff().dropna()
    if method == "naive":
        return 0.0
    if method == "drift12":
        return float(change.iloc[-12:].mean() * h)
    if method == "drift60":
        return float(change.iloc[-60:].mean() * h)
    if method == "ar1":
        window = change.iloc[-120:]
        y, x = window.iloc[1:].values, window.iloc[:-1].values
        phi, const = np.polyfit(x, y, 1)
        last, total = window.iloc[-1], 0.0
        for _ in range(h):
            last = const + phi * last
            total += last
        return float(total)
    raise ValueError(f"Unknown method: {method}")


def realised_change(rate, origin, h):
    """log(S[t+h] / S[t]) as it turned out, or NaN if t + h is not observed yet."""
    target = origin + h
    if target not in rate.index or np.isnan(rate.get(target, np.nan)):
        return np.nan
    return float(np.log(rate[target] / rate[origin]))


def run_backtest(rate, deposit_kzt, deposit_fx, h, first=FIRST_ORIGIN):
    """One row per origin: forecasts, intervals, outcome and deposit payoffs."""
    origins = [p for p in rate.index if p >= first and not np.isnan(realised_change(rate, p, h))]
    errors = {m: {} for m in METHODS}           # origin -> actual - forecast, once known
    rows = []
    for origin in origins:
        actual = realised_change(rate, origin, h)
        row = {"origin": str(origin), "horizon": h, "actual": actual}
        for method in METHODS:
            point = forecast_change(rate, origin, h, method)
            known = [e for s, e in errors[method].items() if s + h <= origin]
            if len(known) >= MIN_ERRORS_FOR_INTERVAL:
                lo, hi = np.percentile(known, [10, 90])
            else:
                lo = hi = np.nan
            row[method] = point
            row[f"{method}_lo80"] = point + lo
            row[f"{method}_hi80"] = point + hi
            errors[method][origin] = actual - point
        row["kzt_growth"] = 1 + deposit_kzt[origin] / 100 * h / 12
        row["usd_deposit_rate_growth"] = 1 + deposit_fx[origin] / 100 * h / 12
        rows.append(row)
    return pd.DataFrame(rows).set_index("origin")


def dm_test(loss_a, loss_b, lag):
    """Diebold-Mariano test with Newey-West variance and the Harvey small-sample correction.

    A negative statistic means method A has the smaller loss. Overlapping h-month windows
    make the loss differences autocorrelated up to lag h - 1, hence the HAC variance.
    """
    d = np.asarray(loss_a) - np.asarray(loss_b)
    n = len(d)
    centred = d - d.mean()
    variance = (centred @ centred) / n
    for k in range(1, lag + 1):
        weight = 1 - k / (lag + 1)
        variance += 2 * weight * (centred[k:] @ centred[:-k]) / n
    if variance <= 0:
        return float("nan"), float("nan")
    stat = d.mean() / np.sqrt(variance / n)
    stat *= np.sqrt((n + 1 - 2 * (lag + 1) + (lag + 1) * lag / n) / n)
    return float(stat), float(2 * stats.t.sf(abs(stat), df=n - 1))


def accuracy_table(bt, h):
    """RMSE, MAE (in percent change of the exchange rate), ratio to naive, DM p, coverage."""
    rows = []
    err_naive = (bt["actual"] - bt["naive"]) * 100
    for method in METHODS:
        err = (bt["actual"] - bt[method]) * 100
        covered = ((bt["actual"] >= bt[f"{method}_lo80"]) & (bt["actual"] <= bt[f"{method}_hi80"]))
        has_interval = bt[f"{method}_lo80"].notna()
        stat, p = (np.nan, np.nan)
        if method != "naive":
            stat, p = dm_test(err ** 2, err_naive ** 2, lag=h - 1)
        rows.append({
            "horizon": h, "method": method, "n_origins": len(bt),
            "RMSE_pp": float(np.sqrt((err ** 2).mean())),
            "MAE_pp": float(err.abs().mean()),
            "RMSE_ratio_vs_naive": float(np.sqrt((err ** 2).mean()) / np.sqrt((err_naive ** 2).mean())),
            "MAE_ratio_vs_naive": float(err.abs().mean() / err_naive.abs().mean()),
            "DM_stat": stat, "DM_p": p,
            "coverage80_pct": float(covered[has_interval].mean() * 100) if has_interval.any() else np.nan,
            "n_with_interval": int(has_interval.sum()),
        })
    return pd.DataFrame(rows)


def payoffs(bt):
    """Payoff of each deposit at the end of h months, in tenge and in dollars (per 1 unit)."""
    growth_s = np.exp(bt["actual"])
    out = pd.DataFrame(index=bt.index)
    out["kzt_in_tenge"] = bt["kzt_growth"]
    out["usd_in_tenge"] = bt["usd_deposit_rate_growth"] * growth_s
    out["kzt_in_usd"] = bt["kzt_growth"] / growth_s
    out["usd_in_usd"] = bt["usd_deposit_rate_growth"]
    return out


def decisions_table(bt, h):
    """Regret of 'always tenge', 'always dollar' and of each forecast-based rule."""
    pay = payoffs(bt)
    rows = []
    best_tenge = pay[["kzt_in_tenge", "usd_in_tenge"]].max(axis=1)
    best_usd = pay[["kzt_in_usd", "usd_in_usd"]].max(axis=1)

    def regret(choice_usd, goal):
        if goal == "tenge":
            chosen = np.where(choice_usd, pay["usd_in_tenge"], pay["kzt_in_tenge"])
            return (best_tenge - chosen) * 100
        chosen = np.where(choice_usd, pay["usd_in_usd"], pay["kzt_in_usd"])
        return (best_usd - chosen) * 100

    strategies = {"always tenge deposit": pd.Series(False, index=bt.index),
                  "always dollar deposit": pd.Series(True, index=bt.index)}
    for method in METHODS:
        forecast_usd_payoff = bt["usd_deposit_rate_growth"] * np.exp(bt[method])
        strategies[f"follow forecast: {method}"] = forecast_usd_payoff > bt["kzt_growth"]
    for goal in ("tenge", "usd"):
        base = regret(strategies["always tenge deposit"], goal)
        for name, choice in strategies.items():
            r = regret(choice, goal)
            stat, p = (np.nan, np.nan)
            if name not in ("always tenge deposit",):
                stat, p = dm_test(r.values, base.values, lag=h - 1)
            rows.append({"horizon": h, "household goal": goal, "strategy": name,
                         "dollar deposit chosen, % of origins": float(np.mean(choice) * 100),
                         "mean regret, % of principal": float(r.mean()),
                         "worst regret, % of principal": float(r.max()),
                         "DM p vs always tenge": p})
    return pd.DataFrame(rows)


def by_period_table(bt, h):
    rows = []
    for label, start, end in PERIODS:
        part = bt.loc[start:end] if hasattr(bt.index, "min") else bt
        part = bt[(bt.index >= start) & (bt.index <= end)]
        if len(part) < 6:
            continue
        err_naive = (part["actual"] - part["naive"]) * 100
        for method in METHODS[1:]:
            err = (part["actual"] - part[method]) * 100
            rows.append({"horizon": h, "period": label, "method": method, "n_origins": len(part),
                         "RMSE_ratio_vs_naive": float(np.sqrt((err ** 2).mean())
                                                      / np.sqrt((err_naive ** 2).mean()))})
        pay = payoffs(part)
        rows.append({"horizon": h, "period": label, "method": "tenge deposit won, % of origins",
                     "n_origins": len(part),
                     "RMSE_ratio_vs_naive": float((pay["kzt_in_tenge"] > pay["usd_in_tenge"]).mean() * 100)})
    return pd.DataFrame(rows)


def latest_forecast(rate, deposit_kzt, deposit_fx, h):
    """The forecast made at the last observed month, for the pre-registration."""
    origin = rate.dropna().index[-1]
    out = {"origin": str(origin), "target": str(origin + h), "horizon": h,
           "last_rate": float(rate[origin]),
           "deposit_rate_kzt": float(deposit_kzt[origin]), "deposit_rate_fx": float(deposit_fx[origin])}
    # 80% interval from the method's own past h-month errors; every backtest origin has a
    # realised outcome by the last observed month, so all of them are known at this origin.
    history = run_backtest(rate, deposit_kzt, deposit_fx, h)
    for method in METHODS:
        point = forecast_change(rate, origin, h, method)
        low, high = np.percentile(history["actual"] - history[method], [10, 90])
        out[f"{method}_change_pct"] = float((np.exp(point) - 1) * 100)
        out[f"{method}_rate"] = float(rate[origin] * np.exp(point))
        out[f"{method}_lo80_rate"] = float(rate[origin] * np.exp(point + low))
        out[f"{method}_hi80_rate"] = float(rate[origin] * np.exp(point + high))
    growth_kzt = 1 + deposit_kzt[origin] / 100 * h / 12
    growth_fx = 1 + deposit_fx[origin] / 100 * h / 12
    out["breakeven_change_pct"] = float((growth_kzt / growth_fx - 1) * 100)
    return out


def main():
    rate, dep_kzt, dep_fx = read_inputs()
    OUT.mkdir(exist_ok=True)
    forecasts, accuracy, decisions, periods = [], [], [], []
    for h in HORIZONS:
        bt = run_backtest(rate, dep_kzt, dep_fx, h)
        forecasts.append(bt.reset_index())
        accuracy.append(accuracy_table(bt, h))
        decisions.append(decisions_table(bt, h))
        periods.append(by_period_table(bt, h))
        print(f"h = {h:>2} months: {len(bt)} origins, {bt.index[0]} to {bt.index[-1]}")
    pd.concat(forecasts).to_csv(OUT / "fx_backtest_forecasts.csv", index=False)
    acc = pd.concat(accuracy)
    acc.to_csv(OUT / "fx_backtest_accuracy.csv", index=False)
    pd.concat(decisions).to_csv(OUT / "fx_backtest_decisions.csv", index=False)
    pd.concat(periods).to_csv(OUT / "fx_backtest_by_period.csv", index=False)
    print(acc[acc["horizon"] == MAIN_HORIZON].round(3).to_string(index=False))
    print(f"\nLatest forecast: {latest_forecast(rate, dep_kzt, dep_fx, MAIN_HORIZON)}")


if __name__ == "__main__":
    main()
