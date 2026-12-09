"""
Static website for GitHub Pages: "Tenge or dollars?" (presentation layer only).

Reads model/endterm_artifact.json (every number) and prereg/reality_check.json (the frozen
Reality Check) and writes plain HTML into docs/: index.html (the story in seven beats),
methods.html (methods and limits), run.html (run it yourself) and docs/data/ (downloads).
Nothing is estimated here. Charts are inline SVG, so the pages load fast and work on a
360 px phone without any JavaScript library. The only script is the deposit calculator,
which applies the break-even formula to what the visitor types.

Run from the project folder:
    python src/build_site.py
"""

import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "model" / "endterm_artifact.json"
REALITY = ROOT / "prereg" / "reality_check.json"
OUT = ROOT / "docs"
REPO = "https://github.com/Yasmin-project-data/dollarization"
BRANCH = "endterm"

BLUE, ORANGE, GREY, INK = "#0072B2", "#D55E00", "#6b6b6b", "#1a1a1a"

art = json.loads(ARTIFACT.read_text(encoding="utf-8"))
rc = json.loads(REALITY.read_text(encoding="utf-8"))
N, HH, TR, MD, DATA = art["numbers"], art["household"], art["treasury"], art["model"], art["data"]
DEC = art["decision"]["primary"]


def e(text):
    return html.escape(str(text))


def p1(x):
    return f"{x:.1f}"


# ---------------------------------------------------------------- charts (inline SVG)

def line_chart(title, desc, xs, series, y_label):
    """xs: list of 'YYYY-MM'; series: list of (name, colour, values)."""
    w, h, l, r, t, b = 420, 260, 34, 8, 22, 30
    vals = [v for _, _, ys in series for v in ys]
    lo, hi = min(vals + [0]), max(vals)
    lo, hi = 5 * int(lo // 5) - 5, 5 * int(hi // 5) + 5
    def X(i): return l + (w - l - r) * i / (len(xs) - 1)
    def Y(v): return t + (h - t - b) * (hi - v) / (hi - lo)
    g = []
    for tick in range(lo, hi + 1, 10):
        g.append(f'<line x1="{l}" x2="{w-r}" y1="{Y(tick):.1f}" y2="{Y(tick):.1f}" stroke="#e5e5e5"/>'
                 f'<text x="{l-6}" y="{Y(tick)+4:.1f}" text-anchor="end">{tick}</text>')
    g.append(f'<line x1="{l}" x2="{w-r}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" stroke="{GREY}" stroke-dasharray="3 3"/>')
    for i, x in enumerate(xs):
        if x[5:7] == "01" and int(x[:4]) % 3 == 1:
            g.append(f'<text x="{X(i):.1f}" y="{h-b+18}" text-anchor="middle">{x[:4]}</text>')
    for name, colour, ys in series:
        pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(ys))
        g.append(f'<polyline fill="none" stroke="{colour}" stroke-width="2" points="{pts}"/>')
    legend = "".join(f'<span><i style="background:{c}"></i>{e(n)}</span>' for n, c, _ in series)
    return (f'<figure><figcaption>{e(title)}</figcaption>'
            f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="t{id(title)} d{id(title)}">'
            f'<title id="t{id(title)}">{e(title)}</title><desc id="d{id(title)}">{e(desc)}</desc>'
            f'<text x="2" y="12" class="ax">{e(y_label)}</text>{"".join(g)}</svg>'
            f'<div class="legend">{legend}</div><p class="alt">{e(desc)}</p></figure>')


def bar_chart(title, desc, rows, unit, highlight):
    """rows: list of (label, value). Horizontal bars, label above each bar (fits 360 px)."""
    w, bar, gap, l = 420, 16, 30, 2
    h = len(rows) * (bar + gap) + 6
    top = max(v for _, v in rows) * 1.15
    g = []
    for k, (label, v) in enumerate(rows):
        y = 6 + k * (bar + gap)
        colour = BLUE if label in highlight else "#9cb8cc"
        g.append(f'<text x="{l}" y="{y+12}">{e(label)}</text>'
                 f'<rect x="{l}" y="{y+16}" width="{(w-90)*v/top:.1f}" height="{bar}" fill="{colour}" rx="2"/>'
                 f'<text x="{l+(w-90)*v/top+5:.1f}" y="{y+30}">{v:.2f}{e(unit)}</text>')
    return (f'<figure><figcaption>{e(title)}</figcaption>'
            f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="t{id(title)} d{id(title)}">'
            f'<title id="t{id(title)}">{e(title)}</title><desc id="d{id(title)}">{e(desc)}</desc>'
            f'{"".join(g)}</svg><p class="alt">{e(desc)}</p></figure>')


def table(rows, cols, fmt=None):
    fmt = fmt or {}
    head = "".join(f"<th>{e(c)}</th>" for c in cols)
    body = ""
    for row in rows:
        cells = []
        for c in cols:
            v = row.get(c)
            if v is None:
                v = "–"
            elif isinstance(v, float):
                v = format(v, fmt.get(c, ".3f"))
            cells.append(f"<td>{e(v)}</td>")
        body += "<tr>" + "".join(cells) + "</tr>"
    return f'<div class="tbl"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


# ---------------------------------------------------------------- page shell

CSS = """
:root{--ink:#1a1a1a;--muted:#555;--line:#e3e3e3;--bg:#fff;--soft:#f5f7f9;--blue:#0072B2;--orange:#D55E00}
*{box-sizing:border-box}body{margin:0;font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:var(--ink);background:var(--bg)}
header,main,footer{max-width:820px;margin:0 auto;padding:0 16px}
header{padding-top:18px;border-bottom:1px solid var(--line)}nav{display:flex;flex-wrap:wrap;gap:14px;padding:10px 0}
nav a{color:var(--blue);text-decoration:none;font-weight:600}nav a[aria-current]{color:var(--ink)}
h1{font-size:1.7rem;line-height:1.2;margin:.4em 0 .2em}h2{font-size:1.25rem;margin:1.8em 0 .4em}
.beat{font-size:.78rem;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);display:block}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:14px 0}
.kpi{background:var(--soft);border-radius:8px;padding:10px 12px}.kpi b{display:block;font-size:1.45rem}.kpi span{color:var(--muted);font-size:.85rem}
figure{margin:16px 0}figcaption{font-weight:700;margin-bottom:6px}svg{width:100%;height:auto;font-size:13px;fill:#333;max-width:680px}
.ax{fill:var(--muted)}.legend{display:flex;flex-wrap:wrap;gap:14px;font-size:.85rem}.legend i{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:5px;vertical-align:-1px}
.alt{font-size:.82rem;color:var(--muted);margin:.3em 0}
.tbl{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.88rem}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th{background:var(--soft)}
.box{border-left:6px solid var(--blue);background:var(--soft);padding:10px 14px;border-radius:4px;margin:12px 0}
.ask{border-left-color:var(--orange)}
.calc{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}.calc label{font-size:.88rem;color:var(--muted)}
.calc input,.calc select{width:100%;font:inherit;padding:6px;border:1px solid #bbb;border-radius:6px}
#result{font-size:1.05rem;margin-top:10px}code{background:var(--soft);padding:1px 4px;border-radius:3px;font-size:.9em}pre{background:var(--soft);padding:10px;overflow-x:auto;border-radius:6px}
footer{border-top:1px solid var(--line);margin-top:40px;padding:14px 16px 30px;color:var(--muted);font-size:.85rem}
"""


def page(name, title, body):
    links = [("index.html", "Home"), ("methods.html", "Methods and limits"), ("run.html", "Run it yourself")]
    nav = "".join(f'<a href="{h}"{" aria-current=page" if h == name else ""}>{t}</a>' for h, t in links)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="Tenge or dollar deposit: a decision aid for Kazakh households, KBTU student project.">
<style>{CSS}</style></head><body>
<header><nav aria-label="Main">{nav}</nav></header><main>{body}</main>
<footer>Educational project of two KBTU students (Data Analysis and Economic Forecasting). Not investment advice.
Data to {e(art['meta']['data_last_month'])}; numbers built {e(art['meta']['generated_at'][:10])} from
<code>model/endterm_artifact.json</code>. Source code: <a href="{REPO}/tree/{BRANCH}">{REPO}</a> (branch {BRANCH}).</footer>
</body></html>"""


# ---------------------------------------------------------------- home: seven beats

hist = HH["history"]
tenge_goal = [d for d in HH["decisions"] if d["horizon"] == 12 and d["household goal"] == "tenge"]
regret_rows = sorted(((d["strategy"], d["mean regret, % of principal"]) for d in tenge_goal), key=lambda x: x[1])
acc = sorted(HH["accuracy"], key=lambda d: d["RMSE_ratio_vs_naive"])
scen = {row["scenario"]: row for row in HH["scenario_table"]}
rule = TR["rule"]
fields = {"breakeven_pct": p1(N["breakeven_change"]), "p90_pct": p1(N["depreciation_p90"]),
          "regret_tenge": p1(N["regret_mean_tengegoal_tenge"]), "regret_usd": p1(N["regret_mean_tengegoal_usd"]),
          "worst_tenge": p1(N["regret_worst_tengegoal_tenge"]), "worst_usd": p1(N["regret_worst_tengegoal_usd"])}

chart1 = line_chart(
    f"The tenge deposit beat the dollar deposit in {N['tenge_won_share']:.0f}% of 12-month windows",
    f"Two lines: the 12-month return of a tenge deposit and of a dollar deposit valued in tenge, by month of opening "
    f"({hist[0]['period'][:7]} to {hist[-1]['period'][:7]}). The tenge line is above the dollar line most of the time; the dollar "
    f"line jumps above it only before large devaluations.",
    [d["period"] for d in hist],
    [("Tenge deposit", BLUE, [d["KZT deposit, %"] for d in hist]),
     ("Dollar deposit, in tenge", ORANGE, [d["USD deposit in tenge, %"] for d in hist])],
    "Return over 12 months, %")
chart2 = bar_chart(
    f"Keeping savings in tenge cost least: {p1(N['regret_mean_tengegoal_tenge'])}% of the amount on average, "
    f"against {p1(N['regret_mean_tengegoal_usd'])}% for always dollars",
    "Bars: mean regret (loss against the better deposit, % of the amount) of each strategy for a household whose goal "
    "is in tenge, 12-month deposits opened 2016-01 to 2025-08. The shortest bars are 'always tenge' and 'follow the naive forecast'.",
    regret_rows, "%", {"always tenge deposit", "follow forecast: naive"})
chart3 = bar_chart(
    f"No method forecast the exchange rate better than 'it stays where it is' (best other: {N['fx_best_other_ratio']:.2f} times its error)",
    f"Bars: 12-month forecast error (RMSE) of each method divided by the naive error, {N['fx_origins']} monthly origins. "
    "Naive is 1.00; every other method is above 1, so worse.",
    [(d["method"], d["RMSE_ratio_vs_naive"]) for d in acc], "×", {"naive"})

calc_scen = "".join(f'<option value="{row["tenge change, %"]:.2f}"{" selected" if "median" in s else ""}>{e(s)}: {row["tenge change, %"]:+.1f}%</option>'
                    for s, row in scen.items())

home = f"""
<h1>Tenge or dollars? Where should a household keep its savings for the next year?</h1>
<p>A decision aid for Kazakh households choosing the currency of a 12-month deposit. Latest data: {e(art['meta']['data_last_month'])}.</p>
<div class="kpis">
<div class="kpi"><b>{p1(N['deposit_rate_kzt'])}%</b><span>tenge deposit rate (average)</span></div>
<div class="kpi"><b>{p1(N['deposit_rate_fx'])}%</b><span>dollar deposit rate (average)</span></div>
<div class="kpi"><b>{p1(N['breakeven_change'])}%</b><span>tenge weakening needed for dollars to win</span></div>
<div class="kpi"><b>{N['tenge_won_share']:.0f}%</b><span>of past years the tenge deposit won</span></div>
</div>

<h2><span class="beat">1 · The decision</span>Who decides what, and when</h2>
<p><b>Who:</b> {e(DEC['decision_maker'])}<br><b>Decision:</b> {e(DEC['decision'])}<br>
<b>Without this page:</b> {e(DEC['without_product'])}</p>

<h2><span class="beat">2 · The tension</span>Dollars feel safe, but safety has a price</h2>
<p>A dollar deposit pays {p1(N['deposit_rate_fx'])}% and a tenge deposit {p1(N['deposit_rate_kzt'])}%. The dollar deposit pays more
only if the tenge weakens by more than <b>{p1(N['breakeven_change'])}%</b> within the year. Since 2016 the median 12-month
weakening was {p1(N['depreciation_median'])}%; more than {p1(N['depreciation_p90'])}% happened in only one year in ten.</p>

<h2><span class="beat">3 · The evidence</span>What the last ten years show</h2>
{chart1}
{chart2}
{chart3}

<h2><span class="beat">4 · The forecast</span>What we expect, frozen before the outcome</h2>
<p><b>12 months ahead</b> (frozen in <a href="{REPO}/blob/{BRANCH}/prereg/prereg.md">prereg/prereg.md</a>): from the end of
{e(N['forecast_origin'])} to {e(N['forecast_target'])}, the naive forecast is {p1(N['forecast_naive_rate'])} KZT per USD,
80% interval {N['forecast_naive_lo80']:.0f} to {N['forecast_naive_hi80']:.0f}. Its interval held the outcome in
{N['fx_naive_coverage']:.0f}% of past months.</p>
<div class="box"><b>Reality Check.</b> Frozen on {e(rc['frozen_on'])} (commit time in
<a href="{REPO}/blob/{BRANCH}/prereg/reality_check.md">prereg/reality_check.md</a>): official USD/KZT rate for
{e(rc['target_date'])}: forecast <b>{rc['point']:.2f}</b>, 80% interval {rc['lo80']:.2f} to {rc['hi80']:.2f}
(naive, last known {rc['last_value']:.2f}).<br>
{('Result: actual <b>' + format(rc['actual'], '.2f') + '</b>, error ' + format(rc['actual'] - rc['point'], '+.2f') + ' KZT, ' + ('inside' if rc['lo80'] <= rc['actual'] <= rc['hi80'] else 'outside') + ' the 80% interval.') if rc.get('actual') is not None else 'Result: not published yet; it will be added here unchanged, whether the forecast is close or not.'}</div>

<h2><span class="beat">5 · The mechanism</span>Try your own numbers</h2>
<p>Plain arithmetic: the dollar deposit wins only when the tenge weakens by more than the break-even.</p>
<form class="calc" oninput="calc()" onsubmit="return false">
<div><label for="amt">Amount, tenge</label><input id="amt" type="number" min="10000" step="100000" value="{HH['defaults']['amount_kzt']}"></div>
<div><label for="mon">Months</label><input id="mon" type="number" min="1" max="12" value="{HH['defaults']['months']}"></div>
<div><label for="rk">Tenge rate, % a year</label><input id="rk" type="number" step="0.1" value="{N['deposit_rate_kzt']}"></div>
<div><label for="rf">Dollar rate, % a year</label><input id="rf" type="number" step="0.1" value="{N['deposit_rate_fx']}"></div>
<div style="grid-column:1/-1"><label for="sc">Tenge change over the term (past 12-month quantiles)</label>
<select id="sc" onchange="document.getElementById('ch').value=this.value;calc()">{calc_scen}</select></div>
<div><label for="ch">or your own: tenge change, % (+ = weaker)</label><input id="ch" type="number" step="0.5" value="{N['depreciation_median']:.2f}"></div>
</form>
<p id="result" aria-live="polite"></p>
<script>
function calc(){{var a=+amt.value,m=+mon.value,rk=+document.getElementById('rk').value,rf=+document.getElementById('rf').value,c=+ch.value;
var gk=1+rk/100*m/12,gf=1+rf/100*m/12,k=a*gk,u=a*gf*(1+c/100),be=(gk/gf-1)*100,f=function(x){{return Math.round(x).toLocaleString('en-US')}};
result.innerHTML='Tenge deposit: <b>'+f(k)+' KZT</b> · Dollar deposit: <b>'+f(u)+' KZT</b><br>Better: <b>'+(u>k?'dollar':'tenge')+
' deposit</b> by '+f(Math.abs(u-k))+' KZT. Break-even weakening: <b>'+be.toFixed(1)+'%</b>.';}}calc();
</script>

<h2><span class="beat">6 · The risk</span>When this advice is wrong</h2>
<p>{e(DEC['cost_of_error'].format(**fields))}</p>
<ul>{''.join(f'<li>{e(f)}</li>' for f in art['flags'])}
<li>Rates are National Bank averages, not a bank's offer; no exchange spread, tax or deposit-insurance limit.</li>
<li>The 12-month windows overlap: about ten independent years, not {len(hist)} observations.</li></ul>

<h2><span class="beat">7 · The ask</span>What we ask you to do</h2>
<div class="box ask"><b>Households:</b> before renewing a deposit, ask yourself whether you really expect the tenge to weaken by more
than {p1(N['breakeven_change'])}% this year. If not, the tenge deposit has paid more in {N['tenge_won_share']:.0f}% of past years.
If you need dollars for a known payment, keep that part in dollars and the rest in tenge.<br>
<b>Bank treasuries (secondary view):</b> the dollarization signal for {e(rule['latest']['period'])} is
<b>{e(rule['latest']['label'])}</b>: {e(rule['latest']['action'])} (rule in <a href="methods.html#treasury">Methods</a>).</div>
"""

# ---------------------------------------------------------------- methods and limits

coef = MD["coefficients"]
methods = f"""
<h1>Methods and limits</h1>
<p>Every number on this site is read from <code>model/endterm_artifact.json</code>; each one has a row in
<a href="data/evidence_ledger.csv">ledger/evidence_ledger.csv</a> with its source, script and file.</p>

<h2>Levels of evidence</h2>
<ul>{''.join(f'<li><b>{e(k.capitalize())}:</b> {e(v)}</li>' for k, v in art['decision']['levels_of_evidence'].items())}</ul>

<h2>Household view: exchange rate 12 months ahead</h2>
<p>Rolling-origin backtest, {N['fx_origins']} monthly origins from 2016-01; every method is refitted with data known at the origin only.</p>
{table(HH['accuracy'], ['method', 'RMSE_pp', 'MAE_pp', 'RMSE_ratio_vs_naive', 'DM_p', 'coverage80_pct'], {'coverage80_pct': '.0f'})}
<p>Regret of each deposit strategy (household goal in tenge or in dollars):</p>
{table([d for d in HH['decisions'] if d['horizon'] == 12], ['household goal', 'strategy', 'dollar deposit chosen, % of origins', 'mean regret, % of principal', 'worst regret, % of principal', 'DM p vs always tenge'], {'dollar deposit chosen, % of origins': '.0f', 'mean regret, % of principal': '.2f', 'worst regret, % of principal': '.2f'})}

<h2 id="treasury">Bank view: dollarization nowcast and signal</h2>
<p>Rule: <b>red</b> if dollarization rises by more than {N['threshold_pp']:.2f} pp in a month and by more than
{N['threshold_const_pp']:.2f} pp at a constant exchange rate; <b>amber</b> if only the first holds; green otherwise.
Thresholds are 90th percentiles of monthly changes, {e(rule['chosen_on'])}.</p>
<p>Model: error-correction (ARDL) model of the monthly change in dollarization, estimated by OLS, with households' net dollar
purchases of the previous month as a driver; final model: {e(MD['final_model'])}. Test period (2024-07 onwards): error
{N['final_model_rmse_ratio']:.2f} times the naive error, Diebold-Mariano p = {N['final_model_dm_p']:.2f} (not significant).
Rolling backtest over {N['nowcast_months']} months: ratio {N['nowcast_rmse_ratio']:.2f}, p = {N['nowcast_dm_p']:.2f};
80% interval held in {N['nowcast_coverage80']:.0f}% of months.</p>
{table(coef, list(coef[0].keys()), {})}
<p>Residual tests of the final model: Ljung-Box (4 lags) p = {N['final_model_lb4_p']:.3f}, (12 lags) p = {N['final_model_lb12_p']:.3f};
Jarque-Bera p = {N['final_model_jb_p']:.4f}. Significance is also checked by GLS with AR(4) errors (in the table).</p>
<p>Do insignificant drivers act through dollar purchases? Indirect effects, bootstrap 95% interval:</p>
{table(MD['mediation'], ['variable', 'a: X -> purchases', 'indirect a*b', '95% CI low', '95% CI high', 'significant indirect'])}
<p>Dollarization scenarios for the next 12 months:</p>
{table(TR['scenarios'], list(TR['scenarios'][0].keys()), {'dollarization 2027-08, %': '.1f', '80% interval low': '.1f', '80% interval high': '.1f', 'change over 12 months, pp': '.2f', 'amber months': '.0f', 'red months': '.0f'})}

<h2>Data cleaning</h2>
<p>{e(DATA['cleaning_rule'])}</p>
{table(DATA['outliers'], list(DATA['outliers'][0].keys()))}

<h2>Limits</h2>
<ul>{''.join(f'<li>{e(f)}</li>' for f in art['flags'])}
<li>The analysis shows associations in 2016–2026, not causes.</li>
<li>The household example uses average rates, 1,000,000 tenge and 12 months; real offers differ.</li>
<li>This is an educational project, not investment advice.</li></ul>
"""

# ---------------------------------------------------------------- run it yourself

run = f"""
<h1>Run it yourself</h1>
<p>Everything on this site is rebuilt from the raw data by one command.</p>
<h2>Windows, one command</h2>
<pre>git clone {REPO}.git
cd dollarization
git checkout {BRANCH}
run_endterm.bat update</pre>
<p><code>run_endterm.bat update</code> creates the Python environment, runs every stage
(<code>python src/update.py</code>: data, cleaning, models, backtests, artifact and ledger, checks) and rebuilds this website
(<code>python src/build_site.py</code>, output in <code>docs/</code>).</p>
<h2>Any system</h2>
<pre>pip install -r requirements.txt
python src/update.py
python src/build_site.py</pre>
<h2>Update with new data (Update Drill)</h2>
<ol><li>Put the new raw file in <code>data/raw/</code> (do not edit the old ones) and note the date in <code>data/raw/SOURCES.md</code>.</li>
<li>Run <code>python src/update.py</code>, then <code>python src/build_site.py</code>.</li>
<li>Check that the checks pass, write a short change note in <code>DECISIONS.md</code>, commit and push.</li></ol>
<h2>Download the data</h2>
<ul><li><a href="data/endterm_artifact.json">endterm_artifact.json</a>: every number on this site</li>
<li><a href="data/evidence_ledger.csv">evidence_ledger.csv</a>: source, script and file of each number</li>
<li><a href="data/monthly.csv">monthly.csv</a>: monthly data set (raw values)</li>
<li><a href="data/monthly_clean.csv">monthly_clean.csv</a>: after outlier cleaning</li>
<li><a href="data/fx_purchases.csv">fx_purchases.csv</a>: households' net dollar purchases in exchange offices</li>
<li><a href="data/deposit_history.csv">deposit_history.csv</a>: 12-month returns of tenge and dollar deposits</li></ul>
<h2>Sources</h2>
{table([{'Source': k, 'Retrieved': v['retrieved']} for k, v in art['meta']['sources'].items()], ['Source', 'Retrieved'])}
"""

# ---------------------------------------------------------------- write

OUT.mkdir(exist_ok=True)
(OUT / ".nojekyll").write_text("", encoding="utf-8")
(OUT / "index.html").write_text(page("index.html", "Tenge or dollars? Deposit desk", home), encoding="utf-8")
(OUT / "methods.html").write_text(page("methods.html", "Methods and limits", methods), encoding="utf-8")
(OUT / "run.html").write_text(page("run.html", "Run it yourself", run), encoding="utf-8")
data_dir = OUT / "data"
data_dir.mkdir(exist_ok=True)
shutil.copy(ARTIFACT, data_dir / "endterm_artifact.json")
shutil.copy(ROOT / "ledger" / "evidence_ledger.csv", data_dir / "evidence_ledger.csv")
for name in ["monthly.csv", "monthly_clean.csv", "fx_purchases.csv"]:
    shutil.copy(ROOT / "data" / "processed" / name, data_dir / name)
with open(data_dir / "deposit_history.csv", "w", encoding="utf-8") as f:
    cols = list(hist[0].keys())
    f.write(",".join(cols) + "\n")
    for row in hist:
        f.write(",".join(str(row[c]) for c in cols) + "\n")
print("Website written to docs/: index.html, methods.html, run.html and docs/data/")
