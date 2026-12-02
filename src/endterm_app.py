"""
Website for the endterm: "Tenge or dollars? A deposit desk for Kazakh households".

Presentation layer only. It reads model/endterm_artifact.json (built by src/build_artifact.py)
and never estimates anything. Every number comes from that file; its provenance is in
ledger/evidence_ledger.csv. The only arithmetic is the deposit calculator, which applies
the break-even formula to the inputs the visitor types in.

Run from the project folder:
    streamlit run src/endterm_app.py
"""

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ARTIFACT = Path("model/endterm_artifact.json")
LEDGER = Path("ledger/evidence_ledger.csv")

# Colour-blind-safe palette (Okabe-Ito)
BLUE, ORANGE, VERMILLION, GREEN, GREY = "#0072B2", "#E69F00", "#D55E00", "#009E73", "#6b6b6b"
SIGNAL_COLOURS = {"green": GREEN, "amber": ORANGE, "red": VERMILLION}

st.set_page_config(page_title="Tenge or dollars?", layout="wide")


@st.cache_data
def read_artifact(path, modified):
    """Cached by file modification time, so a renamed or rebuilt file is noticed."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_artifact():
    try:
        return read_artifact(str(ARTIFACT), ARTIFACT.stat().st_mtime)
    except (FileNotFoundError, json.JSONDecodeError, KeyError):
        return None


art = load_artifact()
if art is None or "numbers" not in art:
    st.title("Tenge or dollars?")
    st.error(
        f"The model file `{ARTIFACT}` was not found or could not be read, so the numbers "
        "cannot be shown. Rebuild it with: `python src/update.py`"
    )
    st.stop()

N = art["numbers"]
HH, TR, MD, DATA = art["household"], art["treasury"], art["model"], art["data"]


def pct(value, digits=1):
    return f"{value:.{digits}f}%"


# ---------------------------------------------------------------------------
# Front page: the decision and the evidence (story beats 1-3)
# ---------------------------------------------------------------------------

st.title("Tenge or dollars? Where should a household put its savings?")
st.caption(
    f"Deposit desk for Kazakh households. Data to {art['meta']['data_last_month']}; "
    f"numbers built {art['meta']['generated_at'][:10]}. A draft of the team's endterm; "
    "decision, rule and limits are below."
)

dec = art["decision"]["primary"]
fields = {
    "breakeven_pct": f"{N['breakeven_change']:.1f}",
    "p90_pct": f"{N['depreciation_p90']:.1f}",
    "regret_tenge": f"{N['regret_mean_tengegoal_tenge']:.1f}",
    "regret_usd": f"{N['regret_mean_tengegoal_usd']:.1f}",
    "worst_tenge": f"{N['regret_worst_tengegoal_tenge']:.1f}",
    "worst_usd": f"{N['regret_worst_tengegoal_usd']:.1f}",
}

c1, c2, c3, c4 = st.columns(4)
c1.metric("Tenge deposit rate (average)", pct(N["deposit_rate_kzt"]))
c2.metric("Dollar deposit rate (average)", pct(N["deposit_rate_fx"]))
c3.metric("Break-even depreciation", pct(N["breakeven_change"]),
          help="The tenge must weaken by more than this over 12 months for the dollar deposit to pay more than the tenge deposit.")
c4.metric("Tenge deposit won", pct(N["tenge_won_share"], 0),
          help="Share of 12-month windows (deposits opened 2016-01 to 2025-08) in which the tenge deposit paid more; same average rates, no spreads or tax.")

st.subheader("1. The decision")
st.write(f"**Who:** {dec['decision_maker']}")
st.write(f"**Decision:** {dec['decision']}")
st.write(f"**When:** {dec['date']}")
st.write(f"**Without this page they would:** {dec['without_product']}")

st.subheader("2. The tension")
st.write(
    f"A dollar deposit pays {pct(N['deposit_rate_fx'])} and a tenge deposit {pct(N['deposit_rate_kzt'])}. "
    f"The dollar deposit wins only if the tenge weakens by more than {pct(N['breakeven_change'])} in a year. "
    f"That happened in {100 - N['tenge_won_share']:.0f}% of 12-month windows since 2016, "
    f"mostly around the large devaluations. For comparison: the median 12-month change was "
    f"{pct(N['depreciation_median'])}, and a stress case (the largest monthly jump in the first month, "
    f"then the median pace) is {pct(N['depreciation_stress'], 0)}."
)

history = pd.DataFrame(HH["history"])
history["period"] = pd.to_datetime(history["period"])
fig = go.Figure()
fig.add_trace(go.Scatter(x=history["period"], y=history["KZT deposit, %"], name="Tenge deposit",
                         line=dict(color=BLUE)))
fig.add_trace(go.Scatter(x=history["period"], y=history["USD deposit in tenge, %"],
                         name="Dollar deposit, valued in tenge", line=dict(color=ORANGE)))
fig.add_hline(y=0, line_dash="dot", line_color=GREY)
fig.update_layout(
    title=f"The tenge deposit beat the dollar deposit in {pct(N['tenge_won_share'], 0)} of 12-month windows",
    yaxis_title="Return over the 12 months after opening, %", xaxis_title="Month the deposit was opened",
    height=380, margin=dict(l=10, r=10, t=50, b=40), legend=dict(orientation="h", y=-0.2),
)
st.plotly_chart(fig, width="stretch")
st.caption("Chart description: two lines of 12-month returns by month of opening, 2016 to 2025. "
           "The tenge line stays well above the dollar line except in months before large depreciations. "
           "Source: National Bank of Kazakhstan rates and exchange rate; team calculations.")

st.subheader("3. The evidence in one table")
period_table = pd.DataFrame(
    [{"Period": p, "Tenge deposit won, % of windows": round(v)} for p, v in HH["tenge_won_by_period"].items()])
st.dataframe(period_table, hide_index=True, width="stretch")

st.subheader("4. What it costs to be wrong, and what the rule says")
st.write(dec["change"].format(**fields))
st.write(dec["cost_of_error"].format(**fields))

st.subheader("What this cannot tell you")
for flag in art["flags"]:
    st.markdown(f"- {flag}")
st.markdown(
    "- The rates are National Bank averages over all household deposits, not an offer from a bank; "
    "no exchange-rate spread, no tax, no deposit-insurance limits.\n"
    "- The 12-month windows overlap, so they are about ten independent years, not 116 observations.\n"
    "- The rule is a decision aid built on past years; it is not a forecast of the tenge.\n"
    "- This page is an educational project of two students. It is not investment advice."
)

# ---------------------------------------------------------------------------
# Tabs: calculator, forecast record, banks, model and data
# ---------------------------------------------------------------------------

tab_calc, tab_forecast, tab_bank, tab_model, tab_data = st.tabs(
    ["Calculator", "Forecast record", "For banks", "Model", "Data and sources"])

with tab_calc:
    st.subheader("Deposit calculator")
    st.caption("Plain arithmetic on what you type. Start values are the latest averages in the data.")
    left, right = st.columns(2)
    amount = left.number_input("Amount, tenge", min_value=10_000,
                               value=int(HH["defaults"]["amount_kzt"]), step=100_000)
    months = left.slider("Months", 3, 12, int(HH["defaults"]["months"]))
    rate_kzt = right.number_input("Tenge deposit rate, % per year", 0.0, 40.0, float(N["deposit_rate_kzt"]), 0.1)
    rate_fx = right.number_input("Dollar deposit rate, % per year", 0.0, 15.0, float(N["deposit_rate_fx"]), 0.1)
    scenarios = {row["scenario"]: row["tenge change, %"] for row in HH["scenario_table"]}
    options = list(scenarios) + ["My own number"]
    choice = st.radio("Tenge change over the deposit term (past quantiles over 12 months)",
                      options, index=options.index("Baseline (median)"), horizontal=True)
    change = (st.slider("Tenge change, % (+ means weaker tenge)", -20.0, 40.0, float(N["depreciation_median"]), 0.5)
              if choice == "My own number" else scenarios[choice])
    growth_kzt = 1 + rate_kzt / 100 * months / 12
    growth_fx = 1 + rate_fx / 100 * months / 12
    tenge_final = amount * growth_kzt
    usd_final = amount * growth_fx * (1 + change / 100)
    breakeven = (growth_kzt / growth_fx - 1) * 100
    a, b, c = st.columns(3)
    a.metric("Tenge deposit at the end", f"{tenge_final:,.0f} KZT")
    b.metric("Dollar deposit at the end", f"{usd_final:,.0f} KZT", delta=f"{usd_final - tenge_final:+,.0f} vs tenge")
    c.metric("Break-even tenge weakening", pct(breakeven))
    st.write(f"**Better in this scenario:** {'dollar' if usd_final > tenge_final else 'tenge'} deposit, "
             f"by {abs(usd_final - tenge_final):,.0f} KZT.")
    grid = pd.DataFrame({"change": [x / 2 for x in range(-40, 81)]})
    grid["usd"] = amount * growth_fx * (1 + grid["change"] / 100)
    chart = go.Figure()
    chart.add_trace(go.Scatter(x=grid["change"], y=[tenge_final] * len(grid), name="Tenge deposit",
                               line=dict(color=BLUE)))
    chart.add_trace(go.Scatter(x=grid["change"], y=grid["usd"], name="Dollar deposit",
                               line=dict(color=ORANGE)))
    chart.add_vline(x=breakeven, line_dash="dot", line_color=GREY, annotation_text="break-even")
    chart.update_layout(title=f"The dollar deposit wins only if the tenge weakens by more than {pct(breakeven)}",
                        xaxis_title="Tenge weakening over the term, %", yaxis_title="Amount at the end, KZT",
                        height=360, margin=dict(l=10, r=10, t=50, b=40), legend=dict(orientation="h", y=-0.25))
    st.plotly_chart(chart, width="stretch")
    st.caption("Chart description: the tenge deposit is a flat line; the dollar deposit rises with the weakening of "
               "the tenge and crosses the flat line at the break-even.")

with tab_forecast:
    st.subheader("Forecast record: the exchange rate 12 months ahead")
    acc = pd.DataFrame(HH["accuracy"])[["method", "RMSE_pp", "MAE_pp", "RMSE_ratio_vs_naive", "DM_p",
                                        "coverage80_pct", "n_origins"]]
    acc.columns = ["Method", "RMSE, pp", "MAE, pp", "RMSE vs naive", "Diebold-Mariano p",
                   "80% interval covered, %", "Origins"]
    st.dataframe(acc.round(3), hide_index=True, width="stretch")
    st.write(
        f"Rolling origin, 2016-01 onwards, each method refitted every month using only data known then. "
        f"The naive rule ('the rate stays where it is') had the lowest error; the best other method had "
        f"{N['fx_best_other_ratio']:.2f} times its error. The naive 80% interval held the outcome in "
        f"{pct(N['fx_naive_coverage'], 0)} of months."
    )
    dec_tab = pd.DataFrame(HH["decisions"])[["household goal", "strategy", "dollar deposit chosen, % of origins",
                                              "mean regret, % of principal", "worst regret, % of principal"]]
    dec_tab.columns = ["Goal in", "Strategy", "Dollar chosen, %", "Mean regret, % of amount", "Worst regret, % of amount"]
    st.markdown("**Regret** (what a wrong choice cost compared with the better deposit):")
    st.dataframe(dec_tab.round(2), hide_index=True, width="stretch")
    st.markdown("**The forecast made now** (frozen in `prereg/prereg.md`):")
    st.write(f"Made at the end of {N['forecast_origin']} for {N['forecast_target']}. "
             f"Naive: {N['forecast_naive_rate']:.1f} KZT per USD "
             f"(80% interval {N['forecast_naive_lo80']:.0f} to {N['forecast_naive_hi80']:.0f}); 12-month average drift: "
             f"{N['forecast_drift12_rate']:.1f}; 5-year drift: {N['forecast_drift60_rate']:.1f}; "
             f"AR(1): {N['forecast_ar1_rate']:.1f}. Last observed: {N['usd_kzt_last']:.1f}.")

with tab_bank:
    st.subheader("For bank treasuries: dollarization signal (secondary view)")
    rule = TR["rule"]
    colour = SIGNAL_COLOURS.get(N["treasury_signal"], GREY)
    st.markdown(f"<div style='border-left:8px solid {colour};padding:8px 12px'>"
                f"<b>{rule['latest']['label']}</b> for {rule['latest']['period']}: {rule['latest']['action']}"
                f"</div>", unsafe_allow_html=True)
    st.write(
        f"Rule: red if dollarization rises by more than {N['threshold_pp']:.2f} pp in a month and by more than "
        f"{N['threshold_const_pp']:.2f} pp at a constant exchange rate; amber if only the first holds. "
        f"Thresholds are the 90th percentile of monthly changes, {rule['chosen_on']}."
    )
    st.write(
        f"One-month-ahead nowcast of dollarization: error {N['nowcast_rmse_ratio']:.2f} times the naive forecast "
        f"over {N['nowcast_months']} months, but the difference is not significant "
        f"(Diebold-Mariano p = {N['nowcast_dm_p']:.2f}); the 80% interval held in {pct(N['nowcast_coverage80'], 0)} of months."
    )
    scen = pd.DataFrame(TR["scenarios"])
    st.dataframe(scen.round(2), hide_index=True, width="stretch")

with tab_model:
    st.subheader("Model behind the dollarization nowcast")
    st.write("Error-correction model of the monthly change in dollarization, with the households' net dollar "
             "purchases of the previous month as an extra driver.")
    st.write(
        f"Final model: {MD['final_model'].lower()}. On the test period (2024-07 onwards) its error is "
        f"{N['final_model_rmse_ratio']:.2f} times the naive error, not significantly different "
        f"(Diebold-Mariano p = {N['final_model_dm_p']:.2f}). Residual tests: Ljung-Box on 4 lags "
        f"p = {N['final_model_lb4_p']:.3f}, on 12 lags p = {N['final_model_lb12_p']:.3f}, Jarque-Bera "
        f"p = {N['final_model_jb_p']:.4f}."
    )
    coef = pd.DataFrame(MD["coefficients"])
    st.dataframe(coef.round(4), hide_index=True, width="stretch")
    st.write("**Do insignificant drivers act through dollar purchases?** (indirect effect, bootstrap 95% interval)")
    st.dataframe(pd.DataFrame(MD["mediation"]).round(3), hide_index=True, width="stretch")
    st.write("Only inflation has a significant indirect effect; its direct and indirect effects have opposite "
             "signs, so this is suppression, not a plain mediation.")
    st.write("**Residual diagnostics, by candidate model**")
    st.dataframe(pd.DataFrame(MD["diagnostics_candidates"]).round(4), hide_index=True, width="stretch")

with tab_data:
    st.subheader("Data and sources")
    sources = pd.DataFrame([{"Source": k, "Retrieved": v["retrieved"]} for k, v in art["meta"]["sources"].items()])
    st.dataframe(sources, hide_index=True, width="stretch")
    st.write(DATA["cleaning_rule"])
    st.dataframe(pd.DataFrame(DATA["outliers"]), hide_index=True, width="stretch")
    st.markdown("**Download:**")
    st.download_button("model/endterm_artifact.json", ARTIFACT.read_bytes(), file_name="endterm_artifact.json")
    if LEDGER.exists():
        st.download_button("ledger/evidence_ledger.csv", LEDGER.read_bytes(), file_name="evidence_ledger.csv")
    st.markdown(
        "**Run it yourself:** `pip install -r requirements.txt`, then `python src/update.py` (rebuilds every "
        "number), then `streamlit run src/endterm_app.py`. Commit: "
        f"`{art['meta']['git_commit']}`."
    )
