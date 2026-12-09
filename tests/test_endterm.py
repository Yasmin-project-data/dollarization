"""
Tests for the endterm work: cleaning, the 12-month exchange-rate backtest, the one-command
pipeline, the artifact with its ledger, and the website.

Run from the project folder:
    python -m pytest tests/test_endterm.py
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import check_endterm  # noqa: E402
import clean_data  # noqa: E402
import fx_backtest  # noqa: E402
import update  # noqa: E402

APP = str(ROOT / "src" / "endterm_app.py")


# ---------------------------------------------------------------------------
# Cleaning can be rebuilt from scratch
# ---------------------------------------------------------------------------

def test_cleaning_rebuilds_the_committed_file():
    monthly = pd.read_csv(ROOT / "data/processed/monthly.csv", parse_dates=["period"], index_col="period")
    rebuilt, log = clean_data.build_clean(monthly)
    committed = pd.read_csv(ROOT / "data/processed/monthly_clean.csv", parse_dates=["period"], index_col="period")
    numeric = committed.select_dtypes("number").columns
    assert list(rebuilt.columns) == list(committed.columns)
    assert np.allclose(rebuilt[numeric].fillna(-999), committed[numeric].fillna(-999), rtol=0, atol=1e-9)
    assert len(log) == len(pd.read_csv(ROOT / "outputs/outlier_log.csv"))


def test_cleaning_replaces_only_far_out_months():
    index = pd.period_range("2016-01", periods=60, freq="M")
    rng = np.random.default_rng(1)
    series = pd.Series(100 + rng.normal(0, 1, 60).cumsum(), index=index)
    series.iloc[30] += 500                          # an obvious outlier
    frame = pd.DataFrame({"x": series})
    frame.index = frame.index.to_timestamp()
    cleaned, rows = clean_data.clean_series(frame, "x", use_log=False)
    assert any(r["month"] == "2018-07" for r in rows)
    assert cleaned.iloc[30] < 200                    # replaced by interpolation
    untouched = [i for i in range(60) if i not in (30, 31)]
    assert np.allclose(cleaned.iloc[untouched], frame["x"].iloc[untouched])


# ---------------------------------------------------------------------------
# No leakage: nothing after the cut-off month may change a forecast
# ---------------------------------------------------------------------------

def make_rate(n=140, seed=3):
    rng = np.random.default_rng(seed)
    index = pd.period_range("2010-01", periods=n, freq="M")
    return pd.Series(300 * np.exp(rng.normal(0.003, 0.02, n).cumsum()), index=index)


@pytest.mark.parametrize("method", fx_backtest.METHODS)
def test_forecast_ignores_values_after_cutoff(method):
    rate = make_rate()
    cutoff = rate.index[100]
    before = fx_backtest.forecast_change(rate, cutoff, 12, method)
    changed = rate.copy()
    changed.iloc[101:] *= 5.0                        # change everything after the cut-off
    assert fx_backtest.forecast_change(changed, cutoff, 12, method) == before


def test_backtest_rows_do_not_depend_on_later_data():
    rate = make_rate()
    deposits = pd.Series(10.0, index=rate.index)
    fx = pd.Series(1.0, index=rate.index)
    first = pd.Period("2016-01", freq="M")
    base = fx_backtest.run_backtest(rate, deposits, fx, 12, first)
    pivot = pd.Period("2019-06", freq="M")
    changed = rate.copy()
    changed[changed.index > pivot] *= 3.0
    other = fx_backtest.run_backtest(changed, deposits, fx, 12, first)
    columns = [c for c in base.columns if c != "actual"]
    safe = [o for o in base.index if pd.Period(o, freq="M") <= pivot]
    assert len(safe) > 20
    pd.testing.assert_frame_equal(base.loc[safe, columns], other.loc[safe, columns])


def test_naive_forecast_is_no_change_and_breakeven_formula():
    rate = make_rate()
    assert fx_backtest.forecast_change(rate, rate.index[100], 12, "naive") == 0.0
    deposits, fx = pd.Series(14.6, index=rate.index), pd.Series(0.9, index=rate.index)
    latest = fx_backtest.latest_forecast(rate, deposits, fx, 12)
    assert latest["breakeven_change_pct"] == pytest.approx((1.146 / 1.009 - 1) * 100)


def test_diebold_mariano_detects_a_clearly_better_method():
    rng = np.random.default_rng(0)
    good, bad = rng.normal(0, 1, 200) ** 2, rng.normal(0, 3, 200) ** 2
    stat, p = fx_backtest.dm_test(good, bad, lag=11)
    assert stat < 0 and p < 0.05


# ---------------------------------------------------------------------------
# One command: the stages are in a safe order
# ---------------------------------------------------------------------------

def test_every_stage_script_exists():
    for name, script, _ in update.STAGES:
        assert (ROOT / script).exists(), f"{script} ({name}) is missing"
    for _, script in update.CHECKS:
        assert (ROOT / script).exists()


def test_stage_order_respects_dependencies():
    order = [script for _, script, _ in update.STAGES]
    pos = {script: i for i, script in enumerate(order)}
    assert pos["src/ingest.py"] < pos["src/clean_data.py"] < pos["src/revision_m2.py"]
    assert pos["src/build_fx_purchases.py"] < pos["src/backtest.py"]
    # both write outputs/final_model_*.csv; the second one holds the final model
    assert pos["src/revision_lags_final.py"] < pos["src/revision_diagnostics_final.py"]
    assert pos["src/fx_backtest.py"] < pos["src/build_artifact.py"]
    assert pos["src/decision_rule.py"] < pos["src/build_artifact.py"]


def test_no_script_blocks_on_a_plot_window():
    """update.py sets MPLBACKEND=Agg; check that it really does so."""
    source = (ROOT / "src/update.py").read_text(encoding="utf-8")
    assert 'MPLBACKEND="Agg"' in source


def test_raw_file_names_are_short_and_ascii():
    """A long Cyrillic file name made `git clone` fail on Windows ("Filename too long")."""
    for path in (ROOT / "data" / "raw").rglob("*"):
        if path.is_file():
            relative = path.relative_to(ROOT).as_posix()
            assert relative.isascii(), relative
            assert len(relative) <= 100, f"{relative} is {len(relative)} characters long"


# ---------------------------------------------------------------------------
# Artifact, ledger and numbers
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def artifact():
    return json.loads((ROOT / "model/endterm_artifact.json").read_text(encoding="utf-8"))


def test_every_number_has_a_ledger_row(artifact):
    ledger = pd.read_csv(ROOT / "ledger/evidence_ledger.csv")
    assert check_endterm.check_consistency(artifact, ledger) == []


def test_headline_equals_the_data(artifact):
    monthly = pd.read_csv(ROOT / "data/processed/monthly.csv")
    assert artifact["numbers"]["dollarization_latest"] == pytest.approx(monthly["dollarization_pct"].iloc[-1], abs=1e-9)


def test_expected_numbers_reproduce(artifact):
    rows, failures = check_endterm.compare_expected(artifact)
    assert failures == 0, "\n".join(r for r in rows if r.startswith("FAIL"))


def test_decision_texts_are_filled_from_numbers(artifact):
    dec = artifact["decision"]["primary"]
    fields = {"breakeven_pct": "1", "p90_pct": "1", "regret_tenge": "1", "regret_usd": "1",
              "worst_tenge": "1", "worst_usd": "1"}
    assert "{" not in dec["change"].format(**fields) and "{" not in dec["cost_of_error"].format(**fields)


# ---------------------------------------------------------------------------
# Website
# ---------------------------------------------------------------------------

def test_app_does_not_estimate_anything():
    source = Path(APP).read_text(encoding="utf-8")
    for forbidden in ("statsmodels", "sm.OLS", ".fit(", "ARDL", "read_csv("):
        assert forbidden not in source, forbidden


def run_app(timeout=60):
    from streamlit.testing.v1 import AppTest
    return AppTest.from_file(APP, default_timeout=timeout).run()


def test_app_renders_and_shows_artifact_numbers(artifact):
    start = time.time()
    at = run_app()
    seconds = time.time() - start
    assert not at.exception
    labels = {m.label: m.value for m in at.metric}
    breakeven = artifact["numbers"]["breakeven_change"]
    assert labels["Break-even depreciation"] == f"{breakeven:.1f}%"
    assert labels["Tenge deposit won"] == f"{artifact['numbers']['tenge_won_share']:.0f}%"
    assert seconds < 20


def test_calculator_default_matches_the_artifact_breakeven(artifact):
    at = run_app()
    labels = {m.label: m.value for m in at.metric}
    n = artifact["numbers"]
    expected = (1 + n["deposit_rate_kzt"] / 100) / (1 + n["deposit_rate_fx"] / 100) - 1
    assert labels["Break-even tenge weakening"] == f"{expected * 100:.1f}%"


def test_calculator_responds_to_the_scenario(artifact):
    at = run_app()
    before = {m.label: m.value for m in at.metric}["Dollar deposit at the end"]
    at.radio[0].set_value("Tenge weakens (p90)").run()
    after = {m.label: m.value for m in at.metric}["Dollar deposit at the end"]
    assert before != after


def test_missing_artifact_gives_a_plain_message(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    at = run_app()
    assert not at.exception
    assert any("not found or could not be read" in e.value for e in at.error)


# ---------------------------------------------------------------------------
# Static website (docs/): seven beats, alt texts, no wide pages
# ---------------------------------------------------------------------------

def test_static_site_builds_with_seven_beats():
    import subprocess, sys
    subprocess.run([sys.executable, str(ROOT / "src" / "build_site.py")], check=True, cwd=ROOT)
    home = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    for beat in ["The decision", "The tension", "The evidence", "The forecast",
                 "The mechanism", "The risk", "The ask"]:
        assert f'<span class="tag">{beat}</span>' in home
    assert home.count('<span class="num">') == 7
    assert home.count("<svg") <= 3 and home.count("<desc") == home.count("<svg")
    for page in ["dollarization.html", "methods.html", "run.html", "data/endterm_artifact.json", "data/evidence_ledger.csv"]:
        assert (ROOT / "docs" / page).exists()
