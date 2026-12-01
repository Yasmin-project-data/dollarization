import numpy as np
import pandas as pd
import plotly.graph_objects as go
import statsmodels.api as sm
import streamlit as st
from pathlib import Path

OUT = Path("outputs")
st.set_page_config(page_title="Dollarization: revision", layout="wide")


def load(name, **kw):
    path = OUT / name
    if not path.exists():
        st.warning(f"{name} not found: run the script that creates it")
        return None
    return pd.read_csv(path, **kw)


PROC = Path("data/processed")
START, H = "2016-01-01", 12
AMBER, RED_BEHAV = 0.60, 0.44          # decision-rule thresholds, pp per month


@st.cache_data
def scenario_model():
    """Final model estimated on all data, plus the starting point and historical ranges for the sliders."""
    clean = pd.read_csv(PROC / "monthly_clean.csv", parse_dates=["period"], index_col="period")
    raw = pd.read_csv(PROC / "monthly.csv", parse_dates=["period"], index_col="period")
    fxp = pd.read_csv(PROC / "fx_purchases.csv", parse_dates=["period"], index_col="period")
    eom = np.log(raw["usd_kzt_eom"])
    ch = eom.loc[START:].diff()
    q1, q3 = ch.quantile([0.25, 0.75])
    bad = ch[(ch < q1 - 3 * (q3 - q1)) | (ch > q3 + 3 * (q3 - q1))].index
    eom_c = eom.copy()
    eom_c.loc[bad] = np.nan
    eom_c = np.exp(eom_c.interpolate(limit_area="inside"))
    purch = fxp["net_usd_purchase_mln_kzt"] / raw["total"].shift(1) * 100
    y = clean["dollarization_pct"].loc[START:]
    s_prev = y.shift(1) / 100
    d = pd.DataFrame({
        "dy": y.diff(), "y_L1": y.shift(1),
        "dep_scaled": (eom_c.pct_change() * 100).loc[START:] * s_prev * (1 - s_prev),
        "rate_spread": clean["rate_spread"].loc[START:],
        "inflation_yoy": clean["inflation_yoy_pct"].loc[START:],
        "log_brent_lag1": np.log(clean["brent_usd"]).shift(1).loc[START:],
        "purchases_L1": purch.shift(1).loc[START:],
    })
    cols = ["y_L1", "dep_scaled", "rate_spread", "inflation_yoy", "log_brent_lag1", "purchases_L1"]
    f = d[["dy"] + cols].dropna()
    fit = sm.OLS(f["dy"], sm.add_constant(f[cols])).fit()
    last = f.index[-1]
    e = raw["usd_kzt_eom"].loc[START:].dropna()
    fx_q = (np.exp(np.log(e / e.shift(12)).dropna().quantile([0.1, 0.5, 0.9])) - 1) * 100
    buy_q = purch.loc[:last].dropna().iloc[-36:].quantile([0.1, 0.5, 0.9])
    rates = raw[["rate_kzt", "rate_fx"]].dropna().iloc[-1] / 100
    return {
        "params": fit.params.to_dict(), "resid": fit.resid.values, "last": last,
        "y0": float(raw["dollarization_pct"].loc[last]), "p0": float(purch.loc[last]),
        "fixed": {"rate_spread": float(clean["rate_spread"].dropna().iloc[-1]),
                  "inflation_yoy": float(clean["inflation_yoy_pct"].dropna().iloc[-1]),
                  "log_brent_lag1": float(np.log(clean["brent_usd"].dropna().iloc[-1]))},
        "hist": raw["dollarization_pct"].loc[:last].iloc[-36:],
        "fx_q": [round(float(v), 1) for v in fx_q], "buy_q": [round(float(v), 2) for v in buy_q],
        "worst": round(float(e.pct_change().max() * 100), 1),
        "rk": float(rates["rate_kzt"]), "rf": float(rates["rate_fx"]),
    }


def simulate(m, dep_path, buying, shocks=None):
    """Run the final model 12 months ahead for a monthly exchange-rate path and a level of USD buying."""
    b = m["params"]
    y_prev, p_prev = m["y0"], m["p0"]
    level, change, behav = [], [], []
    for h in range(H):
        s = y_prev / 100
        dep_s = dep_path[h] * s * (1 - s)
        x = {"const": 1.0, "y_L1": y_prev, "dep_scaled": dep_s, "purchases_L1": p_prev, **m["fixed"]}
        dy = sum(b[k] * x[k] for k in b) + (0.0 if shocks is None else shocks[h])
        y_prev += dy
        level.append(y_prev)
        change.append(dy)
        behav.append(dy - b["dep_scaled"] * dep_s)
        p_prev = buying
    return np.array(level), np.array(change), np.array(behav)
st.title("Deposit dollarization in Kazakhstan: revision after the defence")
st.caption("Work in progress for consultation. All numbers are read from files in outputs/.")

# ---------- Key results ----------
bt_acc = load("backtest_accuracy.csv")
test = load("autocorr_test.csv")
if bt_acc is not None and test is not None:
    m_bt = bt_acc.set_index("forecast").loc["model"]
    m_test = test.set_index("forecast").iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Test MAE vs naive", f"{(1 - m_test['MAE ratio vs naive']) * 100:.0f}% lower")
    c2.metric("Test RMSE vs naive", f"{(1 - m_test['RMSE ratio vs naive']) * 100:.0f}% lower")
    c3.metric("Backtest RMSE vs naive (92 months)", f"{(1 - m_bt['RMSE ratio']) * 100:.0f}% lower")
    c4.metric("Backtest months better than naive", f"{int(m_bt['better months'])} of 92")

tabs = st.tabs(["Model", "Mediation", "Forecast accuracy", "Scenarios", "Deposit calculator", "Data cleaning"])

# ---------- Model ----------
with tabs[0]:
    st.subheader("Final model: ARDL in error-correction form + households' USD purchases (t-1)")
    st.write("Change in dollarization = return to equilibrium + revaluation (end-of-month rate x share x (1 - share)) "
             "+ last month's USD purchases + spread, inflation, Brent.")
    t = load("chosen_model_ols_vs_gls.csv", index_col=0)
    if t is not None:
        st.write("Coefficients by OLS and by GLS with AR(4) errors (GLS accounts for residual autocorrelation):")
        st.dataframe(t.round(4))
    s = load("stationarity_tests.csv")
    if s is not None:
        with st.expander("Stationarity tests"):
            st.dataframe(s)

# ---------- Mediation ----------
with tabs[1]:
    st.subheader("Do the insignificant drivers act through USD purchases?")
    m = load("mediation_purchases.csv")
    if m is not None:
        st.dataframe(m.round(4))
        st.write("Inflation lowers USD purchases (significant indirect effect) and has a weak positive direct effect; "
                 "the two cancel out, which is why inflation looked insignificant.")

# ---------- Forecast accuracy ----------
with tabs[2]:
    st.subheader("Model selection on validation, then test")
    v = load("autocorr_validation.csv")
    if v is not None:
        st.write("Validation 2022-07 to 2024-06 (model chosen here):")
        st.dataframe(v.round(3))
    if test is not None:
        st.write("Test 2024-07 to 2026-08 (opened once, for the chosen model):")
        st.dataframe(test.round(3))
    st.subheader("Rolling-origin backtest, 2019-01 to 2026-08")
    bt = load("backtest_forecasts.csv", index_col=0, parse_dates=True)
    if bt is not None:
        st.line_chart(bt[["actual", "model", "lo80", "hi80"]])
    if bt_acc is not None:
        st.dataframe(bt_acc.round(3))
    by = load("backtest_by_year.csv", index_col=0)
    if by is not None:
        st.write("RMSE ratio vs naive by year (below 1 = model better):")
        st.bar_chart(by["RMSE ratio vs naive"])

# ---------- Scenarios ----------
with tabs[3]:
    m = scenario_model()
    st.subheader("Interactive scenario: move the sliders")
    fq, bq = m["fx_q"], m["buy_q"]
    c1, c2 = st.columns(2)
    fx_year = c1.slider("Tenge change over 12 months, % (+ = weaker tenge)", -15.0, 30.0, float(fq[1]), 0.5)
    c1.caption(f"History since 2016: p10 {fq[0]:+.1f}%, median {fq[1]:+.1f}%, p90 {fq[2]:+.1f}%")
    buying = c2.slider("Households' USD buying, % of deposits per month", 0.0, 2.0, float(bq[1]), 0.05)
    c2.caption(f"Last 3 years: p10 {bq[0]:.2f}, median {bq[1]:.2f}, p90 {bq[2]:.2f}")
    shock = st.checkbox("Add a one-month devaluation shock in month 1")
    shock_size = st.slider("Shock size, %", 0.0, 25.0, float(m["worst"]), 0.5, disabled=not shock)
    st.caption(f"Default shock = the largest one-month weakening since 2016 ({m['worst']:+.1f}%, March 2020). "
               "With a shock, the slider rate applies to the other 11 months.")

    dep_path = np.full(H, ((1 + fx_year / 100) ** (1 / 12) - 1) * 100)
    if shock:
        dep_path[0] = shock_size
    level, change, behav = simulate(m, dep_path, buying)
    rng = np.random.default_rng(2026)
    sims = np.array([simulate(m, dep_path, buying, rng.choice(m["resid"], H))[0] for _ in range(300)])
    lo, hi = np.percentile(sims, [10, 90], axis=0)
    future = pd.date_range(m["last"] + pd.DateOffset(months=1), periods=H, freq="MS")
    amber = change > AMBER
    red = amber & (behav > RED_BEHAV)
    signal = "RED" if red.any() else ("AMBER" if amber.any() else "GREEN")

    k1, k2, k3 = st.columns(3)
    k1.metric(f"Dollarization in {future[-1]:%Y-%m}", f"{level[-1]:.1f}%",
              f"{level[-1] - m['y0']:+.2f} pp vs {m['last']:%Y-%m}", delta_color="inverse")
    k2.metric("80% interval", f"{lo[-1]:.1f}% to {hi[-1]:.1f}%")
    k3.metric("Strongest signal in 12 months", signal)

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=m["hist"].index, y=m["hist"], name="actual", line=dict(color="black", width=3)))
    fig.add_trace(go.Scatter(x=list(future) + list(future[::-1]), y=list(hi) + list(lo[::-1]),
                             fill="toself", fillcolor="rgba(31,119,180,0.15)", line=dict(width=0),
                             name="80% interval"))
    fig.add_trace(go.Scatter(x=future, y=level, name="scenario", line=dict(color="#1f77b4", width=3)))
    if amber.any():
        fig.add_trace(go.Scatter(x=future[amber], y=level[amber], mode="markers", name="amber / red month",
                                 marker=dict(size=13, color=np.where(red[amber], "red", "orange").tolist())))
    fig.update_layout(height=450, yaxis_title="Dollarization, %", margin=dict(t=30))
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Amber: monthly rise above 0.60 pp. Red: also the rise without revaluation above 0.44 pp. "
               "Spread, inflation and Brent are held at their last values. A scenario is 'what if', not a prediction.")

    st.subheader("What this exchange-rate path means for a 1,000,000 tenge deposit")
    total = np.prod(1 + dep_path / 100) - 1
    kzt_end = 1_000_000 * (1 + m["rk"])
    usd_end = 1_000_000 * (1 + m["rf"]) * (1 + total)
    d1, d2, d3 = st.columns(3)
    d1.metric(f"Tenge deposit ({m['rk'] * 100:.1f}%)", f"{kzt_end:,.0f} KZT")
    d2.metric(f"USD deposit ({m['rf'] * 100:.1f}%)", f"{usd_end:,.0f} KZT", f"{usd_end - kzt_end:+,.0f} vs tenge")
    d3.metric("USD deposit wins if the tenge weakens by more than",
              f"{((1 + m['rk']) / (1 + m['rf']) - 1) * 100:.1f}%")
    st.caption("Market-average NBK rates; no taxes or deposit-insurance limits; not financial advice.")

    sc = load("scenarios.csv")
    if sc is not None:
        with st.expander("Fixed 3 x 3 scenario table (from src/scenarios.py)"):
            val_col = [c for c in sc.columns if c.startswith("dollarization")][0]
            st.dataframe(sc.pivot(index="exchange rate", columns="USD buying", values=val_col).round(2))
            st.dataframe(sc.round(2))

# ---------- Deposit calculator ----------
with tabs[4]:
    st.subheader("Tenge or USD deposit?")
    calc = load("deposit_calculator.csv")
    if calc is not None:
        st.write("1,000,000 tenge for one year under the exchange-rate scenarios:")
        st.dataframe(calc.round(0))
    h = load("deposit_history.csv", index_col=0, parse_dates=True)
    if h is not None:
        st.write("Return over the next 12 months for a deposit opened in each month, %:")
        st.line_chart(h[["KZT deposit, %", "USD deposit in tenge, %"]])
        st.write(f"Tenge deposit won in {(h['winner'] == 'KZT').mean() * 100:.0f}% of months since 2016.")
    st.caption("Market-average NBK rates; no taxes or deposit-insurance limits; not financial advice.")

# ---------- Data cleaning ----------
with tabs[5]:
    st.subheader("Outliers replaced (3 x IQR rule, linear interpolation)")
    o = load("outlier_log.csv")
    if o is not None:
        st.dataframe(o)
    log = Path("docs/data_cleaning_log.md")
    if log.exists():
        with st.expander("Full working log"):
            st.markdown(log.read_text(encoding="utf-8"))