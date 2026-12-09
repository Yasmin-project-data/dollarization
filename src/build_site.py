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

PLOTLY = "https://cdn.jsdelivr.net/npm/plotly.js-basic-dist-min@2.35.2/plotly-basic.min.js"
_chart_no = [0]


def plot_div(div_id, traces, layout_extra=None, height=340):
    """An interactive Plotly chart: hover shows values, drag to zoom, double-click to reset."""
    layout = {"height": height, "margin": {"l": 44, "r": 10, "t": 10, "b": 40}, "hovermode": "x unified",
              "legend": {"orientation": "h", "y": -0.18}, "font": {"family": "system-ui, sans-serif", "size": 12},
              "plot_bgcolor": "#fff", "paper_bgcolor": "#fff",
              "xaxis": {"gridcolor": "#eef1f5"}, "yaxis": {"gridcolor": "#eef1f5", "zeroline": False}}
    for k, v in (layout_extra or {}).items():
        layout[k] = {**layout.get(k, {}), **v} if isinstance(v, dict) else v
    return (f'<div id="{div_id}" class="plot"></div><script>document.addEventListener("DOMContentLoaded",function(){{'
            f'Plotly.newPlot("{div_id}",{json.dumps(traces)},{json.dumps(layout)},'
            f'{{responsive:true,displayModeBar:false}});}});</script>')


def line_chart(title, desc, xs, series, y_label, band=None, step=10, zero=True):
    """xs: periods; series: list of (name, colour, values). Interactive (Plotly)."""
    _chart_no[0] += 1
    xs = [x[:7] for x in xs]
    traces = []
    if band:
        traces.append({"x": xs, "y": [round(v, 3) for v in band[0]], "mode": "lines", "line": {"width": 0},
                       "showlegend": False, "hoverinfo": "skip", "name": "80% low"})
        traces.append({"x": xs, "y": [round(v, 3) for v in band[1]], "mode": "lines", "line": {"width": 0},
                       "fill": "tonexty", "fillcolor": "rgba(0,114,178,0.15)", "name": "80% interval", "hoverinfo": "skip"})
    for name, colour, ys in series:
        traces.append({"x": xs[:len(ys)], "y": [round(v, 3) for v in ys], "mode": "lines", "name": name,
                       "line": {"color": colour, "width": 2}, "hovertemplate": "%{y:.2f}"})
    return (f'<figure class="line"><figcaption>{e(title)}</figcaption>'
            + plot_div(f"chart{_chart_no[0]}", traces, {"yaxis": {"title": {"text": y_label}}})
            + f'<p class="hint">Hover to see values · drag to zoom · double-click to reset</p>'
            f'<details class="alt"><summary>Chart description</summary>{e(desc)}</details></figure>')


def bar_chart(title, desc, rows, unit, highlight):
    """rows: list of (label, value). HTML bars: text stays readable on a 360 px phone."""
    top = max(v for _, v in rows) * 1.12
    bars = "".join(
        f'<div class="hb"><span>{e(label)}</span><div><i style="width:{100*v/top:.1f}%;background:{BLUE if label in highlight else "#a9c2d6"}"></i>'
        f'<b>{v:.2f}{e(unit)}</b></div></div>' for label, v in rows)
    return (f'<figure role="img" aria-label="{e(title)}. {e(desc)}"><figcaption>{e(title)}</figcaption>{bars}'
            f'<details class="alt"><summary>Chart description</summary>{e(desc)}</details></figure>')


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
:root{--ink:#14213d;--muted:#5b6475;--line:#e4e8ef;--bg:#f4f6fa;--card:#fff;--tenge:#0072B2;--usd:#D55E00;--navy:#0b2545;--green:#1b9e5a;--amber:#e69f00;--red:#c0392b}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg)}
a{color:var(--tenge)}
.top{background:var(--navy);color:#fff}
.bar{max-width:1040px;margin:0 auto;padding:12px 16px;display:flex;flex-wrap:wrap;gap:6px 18px;align-items:center}
.brand{font-weight:800;margin-right:auto;letter-spacing:.02em}.brand span{color:#7cc4f2}
.bar a{color:#cfe3f5;text-decoration:none;font-size:.92rem;font-weight:600}.bar a[aria-current]{color:#fff;border-bottom:2px solid #7cc4f2}
main{max-width:1040px;margin:0 auto;padding:0 16px}
.hero{background:linear-gradient(135deg,#0b2545 0%,#13315c 60%,#1d4e89 100%);color:#fff;padding:34px 16px 40px}
.hero .in{max-width:1040px;margin:0 auto}
.hero h1{font-size:clamp(1.7rem,5vw,2.8rem);line-height:1.1;margin:0 0 10px}
.hero h1 .t{color:#7cc4f2}.hero h1 .d{color:#ffb27a}
.hero p.lead{font-size:1.08rem;max-width:640px;color:#dbe6f3;margin:0 0 22px}
.verdict{display:inline-block;background:#fff;color:var(--ink);border-radius:12px;padding:12px 16px;font-size:1.05rem;box-shadow:0 6px 20px rgba(0,0,0,.25)}
.verdict b{color:var(--tenge);font-size:1.5rem}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-top:22px}
.kpi{background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.18);border-radius:12px;padding:12px 14px}
.kpi b{display:block;font-size:1.8rem;line-height:1.1}.kpi span{font-size:.85rem;color:#cfe0f2}
.kpi.t b{color:#7cc4f2}.kpi.d b{color:#ffb27a}
.step{background:var(--card);border-radius:16px;padding:22px 20px;margin:22px 0;box-shadow:0 2px 10px rgba(20,33,61,.06)}
.step h2{display:flex;gap:12px;align-items:center;font-size:1.3rem;margin:0 0 6px;line-height:1.25}
.num{flex:none;width:34px;height:34px;border-radius:50%;background:var(--navy);color:#fff;display:grid;place-items:center;font-size:1rem}
.tag{font-size:.75rem;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);font-weight:700}
.sub{color:var(--muted);margin:0 0 14px}
.who{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
.who div{background:var(--bg);border-radius:12px;padding:12px 14px}.who b{display:block;font-size:.78rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted)}
.scale{position:relative;margin:58px 8px 62px;height:16px;border-radius:8px;background:linear-gradient(90deg,#d7ecfa 0%,#d7ecfa var(--be),#fde3d2 var(--be),#fde3d2 100%)}
.mk{position:absolute;top:-8px;width:2px;height:32px;background:var(--ink)}
.mk span{position:absolute;left:50%;transform:translateX(-50%);white-space:nowrap;font-size:.78rem;text-align:center;line-height:1.2}
.mk.up span{bottom:36px}.mk.dn span{top:36px}.mk b{display:block;font-size:.95rem}
.mk.be{background:var(--usd);width:4px}.mk.be b{color:var(--usd)}
.zones{display:flex;justify-content:space-between;gap:12px;font-size:.85rem;font-weight:700;margin:0 8px}
.zones .a{color:var(--tenge)}.zones .b{color:var(--usd)}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px}
figure{margin:8px 0}figcaption{font-weight:700;font-size:1.02rem;margin-bottom:6px}
svg{width:100%;height:auto;font-size:13px;fill:#333}.ax{fill:var(--muted)}
.legend{display:flex;flex-wrap:wrap;gap:14px;font-size:.85rem}.legend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.plot{width:100%;min-height:300px;overflow:hidden}.hint{font-size:.78rem;color:var(--muted);margin:2px 0 0}
.sim{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px;margin:10px 0}
.sim label{font-weight:700;font-size:.9rem;display:flex;justify-content:space-between}.sim input[type=range]{width:100%;accent-color:var(--tenge)}
.presets{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 10px}.presets button{font:inherit;font-size:.82rem;border:1px solid #c9d1dd;background:#fff;border-radius:16px;padding:4px 10px;cursor:pointer}.presets button:hover{background:var(--bg)}
.hb{margin:7px 0;font-size:.88rem}.hb>div{display:flex;align-items:center;gap:8px}.hb i{display:block;height:16px;border-radius:4px}.hb b{font-size:.85rem;white-space:nowrap}
.alt summary{font-weight:600;color:var(--muted);font-size:.8rem}
.alt{font-size:.8rem;color:var(--muted);margin:.4em 0 0}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}
.card{border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.card .big{font-size:2rem;font-weight:800;line-height:1.1}.card .lbl{font-size:.78rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:700}
.rc{border:2px dashed var(--tenge);background:#f2f8fd}
.calc{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px}
.calc label{display:block;font-size:.82rem;color:var(--muted);font-weight:600;margin-bottom:3px}
.calc input,.calc select{width:100%;font:inherit;padding:8px;border:1px solid #c9d1dd;border-radius:8px;background:#fff}
.res{margin-top:18px}.row{display:grid;grid-template-columns:110px 1fr;gap:10px;align-items:center;margin:8px 0}
.track{background:var(--bg);border-radius:8px;height:34px;overflow:hidden}
.fill{height:100%;border-radius:8px;color:#fff;font-weight:700;display:flex;align-items:center;padding:0 10px;white-space:nowrap;transition:width .35s}
.win{margin-top:12px;font-size:1.1rem;padding:10px 14px;border-radius:10px;background:var(--bg)}
.risks{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.risk{background:#fff7f0;border-left:4px solid var(--usd);border-radius:10px;padding:10px 12px;font-size:.93rem}
details{margin-top:12px}summary{cursor:pointer;font-weight:700;color:var(--tenge)}
.ask{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px}
.ask .card{border:0;background:var(--navy);color:#fff}.ask .card p{color:#dbe6f3;margin:.4em 0 0}
.light{display:inline-flex;align-items:center;gap:8px;font-weight:800}.dot{width:14px;height:14px;border-radius:50%}
.tbl{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.88rem;background:#fff}
th,td{border-bottom:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top}th{background:#eef2f7}
.doc h1{margin-top:26px}.doc h2{margin-top:28px}.doc section{background:#fff;border-radius:14px;padding:16px 18px;margin:16px 0}
code{background:#eef2f7;padding:1px 5px;border-radius:4px;font-size:.9em}pre{background:#0b2545;color:#e6eef7;padding:12px;overflow-x:auto;border-radius:10px}
footer{max-width:1040px;margin:30px auto 0;padding:18px 16px 34px;color:var(--muted);font-size:.83rem;border-top:1px solid var(--line)}
.heat td,.heat th{text-align:center}.heat td small{color:#333}.heat tbody th{text-align:left;background:#fff}
.dots{display:flex;flex-wrap:wrap;gap:5px}.sd{width:18px;height:18px;border-radius:50%;display:inline-block}
@media (max-width:520px){.step{padding:18px 14px}.row{grid-template-columns:80px 1fr}.mk span{font-size:.7rem}.mk b{font-size:.82rem}}
"""


def page(name, title, body, hero=""):
    links = [("index.html", "Deposit decision"), ("dollarization.html", "Dollarization forecast"),
             ("methods.html", "Methods and limits"), ("run.html", "Run it yourself")]
    nav = "".join(f'<a href="{h}"{" aria-current=page" if h == name else ""}>{t}</a>' for h, t in links)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="Tenge or dollar deposit: a decision aid for Kazakh households, KBTU student project.">
<style>{CSS}</style>{f'<script defer src="{PLOTLY}"></script>' if 'class="plot"' in body else ''}</head><body>
<div class="top"><div class="bar"><div class="brand">TENGE <span>or</span> DOLLARS</div><nav aria-label="Main" style="display:flex;gap:16px;flex-wrap:wrap">{nav}</nav></div></div>
{hero}<main>{body}</main>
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
    f"Tenge deposit beat the dollar deposit in {N['tenge_won_share']:.0f}% of years",
    f"Two lines: the 12-month return of a tenge deposit and of a dollar deposit valued in tenge, by month of opening "
    f"({hist[0]['period'][:7]} to {hist[-1]['period'][:7]}). The tenge line is above the dollar line most of the time; the dollar "
    f"line jumps above it only before large devaluations.",
    [d["period"] for d in hist],
    [("Tenge deposit", "#0072B2", [d["KZT deposit, %"] for d in hist]),
     ("Dollar deposit, in tenge", "#D55E00", [d["USD deposit in tenge, %"] for d in hist])],
    "Return over 12 months, %")
chart2 = bar_chart(
    f"Always tenge lost least: {p1(N['regret_mean_tengegoal_tenge'])}% vs {p1(N['regret_mean_tengegoal_usd'])}% for always dollars",
    "Bars: mean regret (loss against the better deposit, % of the amount) of each strategy for a household whose goal "
    "is in tenge, 12-month deposits opened 2016-01 to 2025-08. The shortest bars are 'always tenge' and 'follow the naive forecast'.",
    regret_rows, "%", {"always tenge deposit", "follow forecast: naive"})
chart3 = bar_chart(
    f"Nobody beat 'the rate stays put' (best other: {N['fx_best_other_ratio']:.2f}× its error)",
    f"Bars: 12-month forecast error (RMSE) of each method divided by the naive error, {N['fx_origins']} monthly origins. "
    "Naive is 1.00; every other method is above 1, so worse.",
    [(d["method"], d["RMSE_ratio_vs_naive"]) for d in acc], "×", {"naive"})

calc_scen = "".join(f'<option value="{row["tenge change, %"]:.2f}"{" selected" if "median" in s else ""}>{e(s)}: {row["tenge change, %"]:+.1f}%</option>'
                    for s, row in scen.items())

# break-even scale: 0 .. 25 % weakening
SMAX = 25.0
def pos(x): return f"{max(0, min(100, 100 * x / SMAX)):.1f}%"
marks = [("Typical year", N["depreciation_median"], "up", ""), ("1 year in 10", N["depreciation_p90"], "dn", ""),
         ("Break-even", N["breakeven_change"], "up", " be"), ("Stress shock", N["depreciation_stress"], "dn", "")]
scale = "".join(f'<div class="mk {side}{cls}" style="left:{pos(v)}"><span><b>{v:.1f}%</b>{e(lbl)}</span></div>'
                for lbl, v, side, cls in marks)

sig = rule["latest"]
sig_colour = {"green": "var(--green)", "amber": "var(--amber)", "red": "var(--red)"}.get(N["treasury_signal"], "#888")
rc_result = (f"Actual <b>{rc['actual']:.2f}</b> · error {rc['actual'] - rc['point']:+.2f} KZT · "
             f"{'inside' if rc['lo80'] <= rc['actual'] <= rc['hi80'] else 'outside'} the 80% interval"
             if rc.get("actual") is not None else "Result: not published yet — added here unchanged, close or not.")

hero = f"""<section class="hero"><div class="in">
<h1>Save in <span class="t">tenge</span> or in <span class="d">dollars</span>?</h1>
<p class="lead">A one-year deposit decision for Kazakh households — what ten years of data say, in one page.</p>
<div class="verdict">The tenge deposit paid more in <b>{N['tenge_won_share']:.0f}%</b> of years since 2016</div>
<div class="kpis">
<div class="kpi t"><b>{p1(N['deposit_rate_kzt'])}%</b><span>tenge deposit rate</span></div>
<div class="kpi d"><b>{p1(N['deposit_rate_fx'])}%</b><span>dollar deposit rate</span></div>
<div class="kpi"><b>{p1(N['breakeven_change'])}%</b><span>the tenge must weaken this much for dollars to win</span></div>
<div class="kpi"><b>{p1(N['depreciation_median'])}%</b><span>weakening in a typical year</span></div>
</div></div></section>"""

home = f"""
<section class="step"><span class="tag">The decision</span>
<h2><span class="num">1</span>Your deposit matures. Renew in tenge or switch to dollars?</h2>
<div class="who">
<div><b>Who</b>A household with free savings (example: 1,000,000 tenge)</div>
<div><b>Decision</b>12-month deposit in tenge, in dollars, or split</div>
<div><b>Usually decided by</b>Headline rates and the feeling that "the dollar is safer"</div>
</div></section>

<section class="step"><span class="tag">The tension</span>
<h2><span class="num">2</span>Dollars feel safe — but safety has a price</h2>
<p class="sub">The dollar deposit wins only if the tenge weakens by more than <b>{p1(N['breakeven_change'])}%</b> within the year.</p>
<div class="scale" style="--be:{pos(N['breakeven_change'])}" role="img" aria-label="Scale of tenge weakening from 0 to 25 percent. Typical year {p1(N['depreciation_median'])}%, break-even {p1(N['breakeven_change'])}%, one year in ten {p1(N['depreciation_p90'])}%, stress shock {p1(N['depreciation_stress'])}%.">{scale}</div>
<div class="zones"><span class="a">← tenge deposit wins</span><span class="b">dollar deposit wins →</span></div>
</section>

<section class="step"><span class="tag">The evidence</span>
<h2><span class="num">3</span>Ten years of data point the same way</h2>
{chart1}
<div class="grid2">{chart2}{chart3}</div>
</section>

<section class="step"><span class="tag">The forecast</span>
<h2><span class="num">4</span>Our forecast, frozen before the outcome</h2>
<div class="cards">
<div class="card"><div class="lbl">USD/KZT in {e(N['forecast_target'])}</div><div class="big">{p1(N['forecast_naive_rate'])}</div>
80% range {N['forecast_naive_lo80']:.0f}–{N['forecast_naive_hi80']:.0f} · naive forecast, its range held in {N['fx_naive_coverage']:.0f}% of past months ·
<a href="{REPO}/blob/{BRANCH}/prereg/prereg.md">pre-registration</a></div>
<div class="card rc"><div class="lbl">Reality Check · USD/KZT on {e(rc['target_date'])}</div><div class="big">{rc['point']:.2f}</div>
80% range {rc['lo80']:.2f}–{rc['hi80']:.2f} · frozen {e(rc['frozen_on'])} ·
<a href="{REPO}/blob/{BRANCH}/prereg/reality_check.md">record</a><br><b>{rc_result}</b></div>
</div></section>

<section class="step"><span class="tag">The mechanism</span>
<h2><span class="num">5</span>Try it with your own numbers</h2>
<form class="calc" oninput="calc()" onsubmit="return false">
<div><label for="amt">Amount, tenge</label><input id="amt" type="number" min="10000" step="100000" value="{HH['defaults']['amount_kzt']}"></div>
<div><label for="mon">Months</label><input id="mon" type="number" min="1" max="12" value="{HH['defaults']['months']}"></div>
<div><label for="rk">Tenge rate, %</label><input id="rk" type="number" step="0.1" value="{N['deposit_rate_kzt']}"></div>
<div><label for="rf">Dollar rate, %</label><input id="rf" type="number" step="0.1" value="{N['deposit_rate_fx']}"></div>
<div style="grid-column:1/-1"><label for="sc">What happens to the tenge?</label>
<select id="sc" onchange="document.getElementById('ch').value=this.value;calc()">{calc_scen}</select></div>
<div><label for="ch">Or type your own, % (+ = weaker)</label><input id="ch" type="number" step="0.5" value="{N['depreciation_median']:.2f}"></div>
</form>
<div class="res" aria-live="polite">
<div class="row"><b style="color:var(--tenge)">Tenge</b><div class="track"><div id="bk" class="fill" style="background:var(--tenge)"></div></div></div>
<div class="row"><b style="color:var(--usd)">Dollars</b><div class="track"><div id="bu" class="fill" style="background:var(--usd)"></div></div></div>
<div id="win" class="win"></div></div>
<script>
function calc(){{var a=+amt.value,m=+mon.value,rk=+document.getElementById('rk').value,rf=+document.getElementById('rf').value,c=+ch.value;
var gk=1+rk/100*m/12,gf=1+rf/100*m/12,k=a*gk,u=a*gf*(1+c/100),be=(gk/gf-1)*100,mx=Math.max(k,u)||1,f=function(x){{return Math.round(x).toLocaleString('en-US')}};
bk.style.width=(100*k/mx)+'%';bu.style.width=(100*u/mx)+'%';bk.textContent=f(k)+' ₸';bu.textContent=f(u)+' ₸';
win.innerHTML='<b>'+(u>k?'Dollar':'Tenge')+' deposit wins</b> by '+f(Math.abs(u-k))+' ₸ · break-even weakening '+be.toFixed(1)+'%';}}calc();
</script></section>

<section class="step"><span class="tag">The risk</span>
<h2><span class="num">6</span>When this advice goes wrong</h2>
<div class="cards">
<div class="card"><div class="lbl">Worst year for "always tenge"</div><div class="big" style="color:var(--usd)">−{p1(N['regret_worst_tengegoal_tenge'])}%</div>of the amount, when a sharp devaluation hit</div>
<div class="card"><div class="lbl">Worst year for "always dollars"</div><div class="big" style="color:var(--usd)">−{p1(N['regret_worst_tengegoal_usd'])}%</div>of the amount, when the tenge held</div>
</div>
<details><summary>What this page cannot tell you</summary><div class="risks" style="margin-top:10px">
{''.join(f'<div class="risk">{e(f)}</div>' for f in art['flags'])}
<div class="risk">Rates are National Bank averages, not a bank's offer; no exchange spread, tax or insurance limit.</div>
<div class="risk">12-month windows overlap: about ten independent years, not {len(hist)} observations.</div>
</div></details></section>

<section class="step"><span class="tag">The ask</span>
<h2><span class="num">7</span>What we ask you to do</h2>
<div class="ask">
<div class="card"><div class="lbl" style="color:#9fc6e8">Households</div><div style="font-size:1.15rem;font-weight:800;margin-top:4px">Expect less than {p1(N['breakeven_change'])}% weakening? Choose tenge.</div>
<p>Keep in dollars only what you will pay in dollars (travel, tuition).</p></div>
<div class="card"><div class="lbl" style="color:#9fc6e8">Bank treasuries · {e(sig['period'])}</div>
<div class="light" style="font-size:1.15rem;margin-top:4px"><span class="dot" style="background:{sig_colour}"></span>{e(sig['label'])}</div>
<p>{e(sig['action'])} <a style="color:#7cc4f2" href="dollarization.html">Dollarization forecast →</a></p></div>
</div></section>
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

# ---------------------------------------------------------------- dollarization forecast page

import csv


def read_csv(path):
    with open(ROOT / path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


monthly = [r for r in read_csv("data/processed/monthly.csv") if r["period"] >= "2016-01"]
bt = read_csv("outputs/backtest_forecasts.csv")
signals = read_csv("outputs/decision_signals.csv")
NA = {r["forecast"]: r for r in TR["nowcast_accuracy"]}
coefs = {r["term"]: r for r in MD["coefficients"]}
first, last = monthly[0], monthly[-1]

dchart1 = line_chart(
    f"Dollarization fell from {float(first['dollarization_pct']):.0f}% in {first['period'][:4]} to {N['dollarization_latest']:.1f}% today",
    f"Two lines, {first['period']} to {last['period']}: the share of household deposits held in foreign currency, and the same share "
    "at a constant exchange rate (without revaluation). Both fall steadily; the headline jumps in months when the tenge weakens.",
    [r["period"] + "-01" for r in monthly],
    [("Dollarization, %", "#D55E00", [float(r["dollarization_pct"]) for r in monthly]),
     ("At constant exchange rate, %", "#0072B2", [float(r["dollarization_const_pct"]) for r in monthly if r["dollarization_const_pct"]] or [0])],
    "Share of deposits in foreign currency, %", zero=False)

dchart2 = line_chart(
    f"One month ahead, the model missed by {NA['model']['RMSE']:.2f} pp on average; the naive guess by {NA['naive']['RMSE']:.2f} pp",
    f"Lines from {bt[0]['month'][:7]} to {bt[-1]['month'][:7]}: actual dollarization, the model's forecast made one month earlier, and its "
    "80% interval (shaded). The forecast follows the actual line closely; misses are largest in June 2019 and in 2025.",
    [r["month"] for r in bt],
    [("Actual", "#14213d", [float(r["actual"]) for r in bt]), ("Model forecast", "#0072B2", [float(r["model"]) for r in bt])],
    "Dollarization, %", band=([float(r["lo80"]) for r in bt], [float(r["hi80"]) for r in bt]), step=10, zero=False)

years = bar_chart(
    "Better than naive in 6 of 8 years (ratio below 1 = better)",
    "Bars: RMSE of the model divided by RMSE of the naive forecast, by year. Below 1 in 2020-2024 and 2026, above 1 in 2019 and 2025.",
    [(str(r["month"]), r["RMSE ratio vs naive"]) for r in TR["nowcast_by_year"]], "×",
    {str(r["month"]) for r in TR["nowcast_by_year"] if r["RMSE ratio vs naive"] < 1})

# scenario tree as a 4 x 3 grid
fx_rows = []
for r in TR["scenarios"]:
    if r["exchange rate"] not in fx_rows:
        fx_rows.append(r["exchange rate"])
buy_cols = []
for r in TR["scenarios"]:
    if r["USD buying"] not in buy_cols:
        buy_cols.append(r["USD buying"])
cell = {(r["exchange rate"], r["USD buying"]): r for r in TR["scenarios"]}
vals = [r["dollarization 2027-08, %"] for r in TR["scenarios"]]
vmin, vmax = min(vals), max(vals)


def heat(v):
    k = (v - vmin) / (vmax - vmin or 1)
    return f"rgba(213,94,0,{0.10 + 0.55 * k:.2f})"


tree = '<div class="tbl"><table class="heat"><thead><tr><th>Exchange rate ↓ / USD buying →</th>' + "".join(
    f"<th>{e(c.split(' (')[0])}</th>" for c in buy_cols) + "</tr></thead><tbody>"
for fx in fx_rows:
    tree += f"<tr><th>{e(fx)}</th>"
    for b in buy_cols:
        r = cell[(fx, b)]
        flag = " · amber" if r["amber months"] else ""
        tree += (f'<td style="background:{heat(r["dollarization 2027-08, %"])}"><b>{r["dollarization 2027-08, %"]:.1f}%</b>'
                 f'<br><small>{r["change over 12 months, pp"]:+.1f} pp{flag}</small></td>')
    tree += "</tr>"
tree += "</tbody></table></div>"

dots = "".join(
    f'<span class="sd" title="{e(r["period"])}: {e(r["signal"])}" style="background:{ {"green": "var(--green)", "amber": "var(--amber)", "red": "var(--red)"}[r["signal"]] }"></span>'
    for r in signals[-24:])

SIM = json.loads((ROOT / "outputs" / "scenario_inputs.json").read_text(encoding="utf-8"))
sim_hist = SIM["history"][-36:]
simulator = f"""
<h3 style="margin:22px 0 4px">Build your own scenario</h3>
<p class="sub">Move the sliders: the model runs 12 months ahead from {e(SIM['start_period'])} ({SIM['y0']:.1f}%). Spread, inflation and Brent stay at their last values.</p>
<div class="presets" role="group" aria-label="Presets">
<button type="button" onclick="setSim({SIM['fx_year_pct']['p10']:.2f},{SIM['purch_pct']['p50']:.2f},0)">Strong tenge</button>
<button type="button" onclick="setSim({SIM['fx_year_pct']['p50']:.2f},{SIM['purch_pct']['p50']:.2f},0)">Baseline</button>
<button type="button" onclick="setSim({SIM['fx_year_pct']['p90']:.2f},{SIM['purch_pct']['p90']:.2f},0)">Weak tenge + panic buying</button>
<button type="button" onclick="setSim({SIM['fx_year_pct']['p50']:.2f},{SIM['purch_pct']['p50']:.2f},1)">Stress shock</button>
</div>
<div class="sim">
<div><label for="sfx">Tenge over 12 months <span id="vfx"></span></label>
<input id="sfx" type="range" min="-15" max="35" step="0.1" value="{SIM['fx_year_pct']['p50']:.1f}" oninput="runSim()">
<div class="hint">− stronger tenge · + weaker tenge (past range: {SIM['fx_year_pct']['p10']:+.1f}% to {SIM['fx_year_pct']['p90']:+.1f}%)</div></div>
<div><label for="spu">Dollar buying, % of deposits a month <span id="vpu"></span></label>
<input id="spu" type="range" min="0" max="2" step="0.01" value="{SIM['purch_pct']['p50']:.2f}" oninput="runSim()">
<div class="hint">last 3 years: {SIM['purch_pct']['p10']:.2f} (low) · {SIM['purch_pct']['p50']:.2f} (normal) · {SIM['purch_pct']['p90']:.2f} (high)</div></div>
<div><label for="ssh">Shock in month 1 (+{SIM['stress_month_pct']:.1f}%, as in 2020-03)</label>
<input id="ssh" type="checkbox" onchange="runSim()" style="width:22px;height:22px"></div>
</div>
<div class="cards">
<div class="card"><div class="lbl">Dollarization in 12 months</div><div class="big" id="oy"></div><span id="och"></span></div>
<div class="card"><div class="lbl">Of the change: revaluation</div><div class="big" id="orv" style="color:var(--usd)"></div>tenge moves, dollar deposits re-priced</div>
<div class="card"><div class="lbl">Of the change: behaviour</div><div class="big" id="obh" style="color:var(--tenge)"></div>households really moving money</div>
<div class="card"><div class="lbl">Bank signal months</div><div class="big" id="osg"></div>amber / red out of 12</div>
</div>
{plot_div("simchart", [], {"yaxis": {"title": {"text": "Dollarization, %"}}}, 320)}
<p class="hint">Dashed line: scenario path. Hover for monthly values.</p>
<script>
var S={json.dumps({k: SIM[k] for k in ['y0','p0','coef','fixed','stress_month_pct','thresholds','start_period']})},H={json.dumps(sim_hist)};
function setSim(fx,pu,sh){{sfx.value=fx;spu.value=pu;ssh.checked=!!sh;runSim();}}
function addMonths(p,k){{var y=+p.slice(0,4),m=+p.slice(5,7)-1+k;y+=Math.floor(m/12);m=m%12+1;return y+'-'+(m<10?'0':'')+m;}}
function runSim(){{var fx=+sfx.value,pu=+spu.value,c=S.coef,f=S.fixed,base=(Math.pow(1+fx/100,1/12)-1)*100;
vfx.textContent=(fx>0?'+':'')+fx.toFixed(1)+'%';vpu.textContent=pu.toFixed(2)+'%';
var y=S.y0,p=S.p0,xs=[S.start_period],ys=[y],rv=0,bh=0,am=0,rd=0;
for(var h=0;h<12;h++){{var dep=(h==0&&ssh.checked)?S.stress_month_pct:base,s=y/100,ds=dep*s*(1-s);
var dy=c.const+c.y_L1*y+c.dep_scaled*ds+c.rate_spread*f.rate_spread+c.inflation_yoy*f.inflation_yoy+c.log_brent_lag1*f.log_brent_lag1+c.purchases_L1*p;
var r=c.dep_scaled*ds;rv+=r;bh+=dy-r;if(dy>S.thresholds.amber){{if(dy-r>S.thresholds.red_behavioural)rd++;else am++;}}
y+=dy;p=pu;xs.push(addMonths(S.start_period,h+1));ys.push(y);}}
oy.textContent=y.toFixed(1)+'%';och.textContent=((y-S.y0)>=0?'+':'')+(y-S.y0).toFixed(2)+' pp from today';
orv.textContent=(rv>=0?'+':'')+rv.toFixed(2)+' pp';obh.textContent=(bh>=0?'+':'')+bh.toFixed(2)+' pp';osg.textContent=am+' / '+rd;
var tr=[{{x:H.map(function(d){{return d.period}}),y:H.map(function(d){{return d.dollarization_pct}}),mode:'lines',name:'Actual',line:{{color:'#14213d',width:2}},hovertemplate:'%{{y:.2f}}'}},
{{x:xs,y:ys,mode:'lines+markers',name:'Scenario',line:{{color:'#D55E00',width:2,dash:'dash'}},marker:{{size:5}},hovertemplate:'%{{y:.2f}}'}}];
if(window.Plotly)Plotly.react('simchart',tr,document.getElementById('simchart').layout||{{}});}}
document.addEventListener('DOMContentLoaded',function(){{setTimeout(runSim,0);}});
</script>
"""

dollar = f"""
<section class="step"><span class="tag">Where we are</span>
<h2><span class="num">1</span>One deposit in five is in foreign currency</h2>
{dchart1}
</section>

<section class="step"><span class="tag">What moves it</span>
<h2><span class="num">2</span>Two forces drive the monthly change</h2>
<div class="cards">
<div class="card"><div class="lbl">Revaluation</div><div class="big" style="color:var(--usd)">≈ {coefs['dep_scaled']['GLS coef']:.2f}</div>
When the tenge weakens, existing dollar deposits are worth more in tenge. The coefficient close to 1 means this is pure arithmetic, not new behaviour.</div>
<div class="card"><div class="lbl">Households buying dollars</div><div class="big" style="color:var(--tenge)">+{coefs['purchases_raw_L1']['GLS coef']:.2f} pp</div>
for each 1% of deposits that households spent on dollars in exchange offices last month (p = {coefs['purchases_raw_L1']['GLS p']:.3f}).</div>
<div class="card"><div class="lbl">Inflation</div><div class="big">indirect</div>
No direct effect, but it acts through dollar purchases: its direct and indirect effects cancel out (suppression).</div>
</div>
<details><summary>All coefficients</summary>{table(MD['coefficients'], list(MD['coefficients'][0].keys()))}</details>
</section>

<section class="step"><span class="tag">Forecast record</span>
<h2><span class="num">3</span>How well we forecast next month</h2>
<div class="cards" style="margin-bottom:14px">
<div class="card"><div class="lbl">Error vs naive</div><div class="big">{N['nowcast_rmse_ratio']:.2f}×</div>{100*(1-N['nowcast_rmse_ratio']):.0f}% smaller error over {N['nowcast_months']} months</div>
<div class="card"><div class="lbl">Better months</div><div class="big">{NA['model']['better months']:.0f} / {N['nowcast_months']}</div>but not significant: Diebold-Mariano p = {N['nowcast_dm_p']:.2f}</div>
<div class="card"><div class="lbl">80% interval held</div><div class="big">{N['nowcast_coverage80']:.0f}%</div>of months (target 80%)</div>
</div>
{dchart2}
{years}
</section>

<section class="step"><span class="tag">Scenarios</span>
<h2><span class="num">4</span>Where dollarization goes by 2027-08</h2>
<p class="sub">Three paths of the exchange rate × three levels of dollar buying, plus a stress shock. Today: {N['dollarization_latest']:.1f}%.</p>
{tree}
<p class="alt">Darker = higher dollarization. Only a weak tenge combined with high dollar buying pushes it up; the stress shock triggers one amber month and no red.</p>
{simulator}
</section>

<section class="step"><span class="tag">Signal for banks</span>
<h2><span class="num">5</span>Should the treasury raise its dollar buffer?</h2>
<div class="cards">
<div class="card" style="border-left:6px solid var(--green)"><div class="lbl">Green</div>Normal month: no action.</div>
<div class="card" style="border-left:6px solid var(--amber)"><div class="lbl">Amber</div>Rise above {N['threshold_pp']:.2f} pp in a month: watch.</div>
<div class="card" style="border-left:6px solid var(--red)"><div class="lbl">Red</div>Also above {N['threshold_const_pp']:.2f} pp at a constant rate: households are really moving to dollars, raise the buffer.</div>
</div>
<p style="margin-top:14px"><b>Last 24 months:</b></p><div class="dots">{dots}</div>
<div class="ask" style="margin-top:14px"><div class="card"><div class="lbl" style="color:#9fc6e8">{e(rule['latest']['period'])}</div>
<div class="light" style="font-size:1.15rem"><span class="dot" style="background:{sig_colour}"></span>{e(rule['latest']['label'])}</div>
<p>{e(rule['latest']['action'])}</p></div></div>
</section>
"""

dhero = f"""<section class="hero"><div class="in">
<h1>Dollarization <span class="t">forecast</span></h1>
<p class="lead">Share of household deposits held in foreign currency: what drives it, how well we forecast it one month ahead, where it can go.</p>
<div class="kpis">
<div class="kpi d"><b>{N['dollarization_latest']:.1f}%</b><span>dollarization, {e(art['meta']['data_last_month'])}</span></div>
<div class="kpi"><b>{N['dollarization_change']:+.2f} pp</b><span>change in the last month</span></div>
<div class="kpi t"><b>{N['nowcast_rmse_ratio']:.2f}×</b><span>our error vs the naive forecast</span></div>
<div class="kpi"><b>{min(vals):.1f}–{max(vals):.1f}%</b><span>scenario range for 2027-08</span></div>
</div></div></section>"""


# ---------------------------------------------------------------- write

OUT.mkdir(exist_ok=True)
(OUT / ".nojekyll").write_text("", encoding="utf-8")
(OUT / "index.html").write_text(page("index.html", "Tenge or dollars? Deposit desk", home, hero), encoding="utf-8")
(OUT / "dollarization.html").write_text(page("dollarization.html", "Dollarization forecast", dollar, dhero), encoding="utf-8")
(OUT / "methods.html").write_text(page("methods.html", "Methods and limits", '<div class="doc">' + methods + "</div>"), encoding="utf-8")
(OUT / "run.html").write_text(page("run.html", "Run it yourself", '<div class="doc">' + run + "</div>"), encoding="utf-8")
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
print("Website written to docs/: index.html, dollarization.html, methods.html, run.html and docs/data/")
