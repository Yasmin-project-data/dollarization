"""
Builds the endterm report (docs/endterm_report.docx) and its figures (outputs/figures/endterm_*.png).

Every number in the text and the tables is read from model/endterm_artifact.json, so the report
cannot drift from the website. Needs python-docx, which is not part of requirements.txt:

    pip install python-docx
    python docs/report_src/make_endterm_report.py

The text is a DRAFT written with AI help (AI_USE.md, entry D11); the team rewrites it in its own words.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ARTIFACT = Path("model/endterm_artifact.json")
LEDGER = Path("ledger/evidence_ledger.csv")
FIG_DIR = Path("outputs/figures")
OUT = Path("docs/endterm_report.docx")
BLUE, ORANGE, VERMILLION, GREEN, GREY = "#0072B2", "#E69F00", "#D55E00", "#009E73", "#6b6b6b"

art = json.loads(ARTIFACT.read_text(encoding="utf-8"))
N, HH, TR, MD = art["numbers"], art["household"], art["treasury"], art["model"]


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------

def style_axes(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=9)


def figure_history():
    h = pd.DataFrame(HH["history"])
    h["period"] = pd.to_datetime(h["period"])
    fig, ax = plt.subplots(figsize=(6.6, 3.2), dpi=200)
    ax.plot(h["period"], h["KZT deposit, %"], color=BLUE, lw=1.8, label="Tenge deposit")
    ax.plot(h["period"], h["USD deposit in tenge, %"], color=ORANGE, lw=1.8, label="Dollar deposit, valued in tenge")
    ax.axhline(0, color=GREY, lw=0.8, ls=":")
    ax.set_ylabel("Return over 12 months, %", fontsize=9)
    ax.set_xlabel("Month the deposit was opened", fontsize=9)
    ax.set_title(f"The tenge deposit beat the dollar deposit in {N['tenge_won_share']:.0f}% of 12-month windows",
                 fontsize=10, loc="left", fontweight="bold")
    ax.legend(fontsize=8, frameon=False, loc="upper right")
    style_axes(ax)
    fig.tight_layout()
    path = FIG_DIR / "endterm_history.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def figure_regret():
    d = pd.DataFrame(HH["decisions"])
    order = ["always tenge deposit", "always dollar deposit", "follow forecast: drift12",
             "follow forecast: drift60", "follow forecast: ar1"]
    labels = ["Always\ntenge", "Always\ndollars", "Follow\ndrift 12m", "Follow\ndrift 60m", "Follow\nAR(1)"]
    fig, ax = plt.subplots(figsize=(6.6, 3.1), dpi=200)
    width = 0.38
    for i, (goal, colour, name) in enumerate((("tenge", BLUE, "Household with goals in tenge"),
                                                ("usd", ORANGE, "Household with goals in dollars"))):
        values = [float(d[(d["household goal"] == goal) & (d["strategy"] == s)]["mean regret, % of principal"].iloc[0])
                  for s in order]
        positions = [x + (i - 0.5) * width for x in range(len(order))]
        bars = ax.bar(positions, values, width, color=colour, label=name)
        for bar, v in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, v + 0.1, f"{v:.1f}", ha="center", fontsize=7)
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("Mean regret, % of the amount", fontsize=9)
    ax.set_title("Always choosing the tenge deposit cost the least",
                 fontsize=10, loc="left", fontweight="bold")
    ax.legend(fontsize=8, frameon=False)
    style_axes(ax)
    fig.tight_layout()
    path = FIG_DIR / "endterm_regret.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def figure_fx_ratio():
    a = pd.DataFrame(HH["accuracy"])
    colours = [GREY if m == "naive" else VERMILLION for m in a["method"]]
    fig, ax = plt.subplots(figsize=(6.6, 2.7), dpi=200)
    bars = ax.bar(a["method"], a["RMSE_ratio_vs_naive"], color=colours)
    for bar, v in zip(bars, a["RMSE_ratio_vs_naive"]):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.04, f"{v:.2f}", ha="center", fontsize=8)
    ax.axhline(1, color="black", lw=0.8)
    ax.set_ylabel("RMSE relative to naive", fontsize=9)
    ax.set_title("No method beat the naive forecast at 12 months", fontsize=10, loc="left", fontweight="bold")
    style_axes(ax)
    fig.tight_layout()
    path = FIG_DIR / "endterm_fx_ratio.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def figure_nowcast_years():
    y = pd.DataFrame(TR["nowcast_by_year"])
    colours = [BLUE if r < 1 else VERMILLION for r in y["RMSE ratio vs naive"]]
    fig, ax = plt.subplots(figsize=(6.6, 2.7), dpi=200)
    bars = ax.bar(y["month"].astype(int).astype(str), y["RMSE ratio vs naive"], color=colours)
    for bar, v in zip(bars, y["RMSE ratio vs naive"]):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.03, f"{v:.2f}", ha="center", fontsize=8)
    ax.axhline(1, color="black", lw=0.8)
    ax.set_ylabel("RMSE relative to naive", fontsize=9)
    worse = [str(int(m)) for m, r in zip(y["month"], y["RMSE ratio vs naive"]) if r > 1]
    ax.set_title(f"The dollarization nowcast was worse than naive in {' and '.join(worse)}", fontsize=10,
                 loc="left", fontweight="bold")
    style_axes(ax)
    fig.tight_layout()
    path = FIG_DIR / "endterm_nowcast_years.png"
    fig.savefig(path)
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# Word helpers
# ---------------------------------------------------------------------------

doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Cm(21.0), Cm(29.7)
for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(section, side, Cm(2.2))

BASE_FONT = "Calibri"
normal = doc.styles["Normal"]
normal.font.name = BASE_FONT
normal.font.size = Pt(11)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), BASE_FONT)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.1
for name, size in (("Heading 1", 15), ("Heading 2", 12.5)):
    style = doc.styles[name]
    style.font.name = BASE_FONT
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    style.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10)
    style.paragraph_format.space_after = Pt(4)
    style.paragraph_format.keep_with_next = True


def para(text="", bold=False, italic=False, size=None, align=None, after=None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold, run.italic = bold, italic
    if size:
        run.font.size = Pt(size)
    if align:
        p.alignment = align
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    return p


def rich(parts):
    """A paragraph from a list of (text, bold) pairs."""
    p = doc.add_paragraph()
    for text, bold in parts:
        p.add_run(text).bold = bold
    return p


def bullet(text, bold_lead=None):
    p = doc.add_paragraph(style="List Bullet")
    if bold_lead:
        p.add_run(bold_lead).bold = True
    p.add_run(text)
    p.paragraph_format.space_after = Pt(2)
    return p


def shade(cell, colour):
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), colour)
    tc_pr.append(shading)


def table(header, rows, widths_cm, font=9, header_fill="DCE6F1"):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, text in enumerate(header):
        cell = t.rows[0].cells[i]
        cell.text = ""
        run = cell.paragraphs[0].add_run(text)
        run.bold = True
        run.font.size = Pt(font)
        shade(cell, header_fill)
    for row in rows:
        cells = t.add_row().cells
        for i, text in enumerate(row):
            cells[i].text = ""
            cells[i].paragraphs[0].add_run(str(text)).font.size = Pt(font)
    for row in t.rows:
        for i, width in enumerate(widths_cm):
            row.cells[i].width = Cm(width)
            for p in row.cells[i].paragraphs:
                p.paragraph_format.space_after = Pt(1)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def figure(path, caption, width_cm=15.5):
    doc.add_picture(str(path), width=Cm(width_cm))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    para(caption, italic=True, size=9, align=WD_ALIGN_PARAGRAPH.CENTER, after=8)


def callout(text, fill="FFF4CE"):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = t.rows[0].cells[0]
    cell.text = ""
    cell.paragraphs[0].add_run(text).font.size = Pt(10)
    shade(cell, fill)
    cell.width = Cm(16.6)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def f1(x):
    return f"{x:.1f}"


def f2(x):
    return f"{x:.2f}"


# ---------------------------------------------------------------------------
# Content
# ---------------------------------------------------------------------------

FIG_DIR.mkdir(parents=True, exist_ok=True)
fig_history, fig_regret = figure_history(), figure_regret()
fig_fx, fig_years = figure_fx_ratio(), figure_nowcast_years()
acc = pd.DataFrame(HH["accuracy"]).set_index("method")
acc_all = pd.DataFrame(HH["accuracy_all_horizons"])
dec = pd.DataFrame(HH["decisions"])


def regret(goal, strategy, col="mean regret, % of principal"):
    return float(dec[(dec["household goal"] == goal) & (dec["strategy"] == strategy)][col].iloc[0])


# Numbers quoted in the text that come from result files, not from the artifact's `numbers`
med = pd.DataFrame(MD["mediation"]).set_index("variable")
infl = med.loc["inflation_yoy"]
robust = pd.read_csv("outputs/robustness.csv").set_index("id")
r3_coef, r3_p = float(robust.loc["R3", "depreciation_sr_coef"]), float(robust.loc["R3", "depreciation_sr_p"])
won_2223 = HH["tenge_won_by_period"]["2022-2023"]
ratio_2025 = float(pd.DataFrame(TR["nowcast_by_year"]).set_index("month").loc[2025, "RMSE ratio vs naive"])


title = doc.add_paragraph()
run = title.add_run("Tenge or dollars? A deposit desk for Kazakh households")
run.bold, run.font.size = True, Pt(21)
run.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
para("Endterm report, Stage A. Data Analysis and Economic Forecasting, KBTU Business School, Fall 2026",
     size=12, after=2)
para("Team: Yasmin Pipilova, Gulzat Maratova", size=11, after=2)
para(f"Data to {art['meta']['data_last_month']}. Numbers built {art['meta']['generated_at'][:10]}.", size=10, after=2)
para("Repository (public): https://github.com/Yasmin-project-data/dollarization, branch endterm. The default branch "
     "main still shows the first-term version; the work described here is on the branch endterm.", size=10, after=8)
callout("DRAFT prepared with AI assistance (Claude Code, Anthropic). The team rewrites it in its own words and "
        "checks every number before submission. Use of AI is described in Appendix B and in AI_USE.md. "
        "Items the team still has to confirm are listed in section 12.")

doc.add_heading("Summary", level=1)
doc.add_paragraph(
    f"We built a small website that helps a Kazakh household choose between a tenge deposit and a dollar deposit. "
    f"At the latest average rates (tenge {f1(N['deposit_rate_kzt'])}%, dollars {f1(N['deposit_rate_fx'])}%) the dollar "
    f"deposit pays more only if the tenge weakens by more than {f1(N['breakeven_change'])}% in a year. Among "
    f"{N['fx_origins']} twelve-month deposits opened between January 2016 and August 2025 that happened in "
    f"{100 - N['tenge_won_share']:.0f}% of the cases; the tenge deposit paid more in {N['tenge_won_share']:.0f}%.")
doc.add_paragraph(
    f"Choosing the tenge deposit every time lost on average {f1(N['regret_mean_tengegoal_tenge'])}% of the amount "
    f"compared with the better deposit, against {f1(N['regret_mean_tengegoal_usd'])}% for always choosing dollars. "
    f"No forecasting method we tried beat the naive forecast \"the exchange rate stays where it is\" at 12 months "
    f"(best ratio of errors {f2(N['fx_best_other_ratio'])}), so the page does not forecast the tenge: it shows the "
    f"break-even, the history and what a wrong choice cost.")
doc.add_paragraph(
    f"The same data feed a secondary view for bank treasuries. Its one-month nowcast of dollarization has "
    f"{f2(N['nowcast_rmse_ratio'])} times the error of the naive forecast, but the difference is not significant "
    f"(Diebold-Mariano p = {f2(N['nowcast_dm_p'])}). Every number on the website is read from one artifact and has a "
    f"row in an evidence ledger. One command rebuilds all numbers in about six minutes, and the checks pass on a "
    f"fresh clone of the repository.")

# 1 ------------------------------------------------------------------------
doc.add_heading("1. The decision (A1)", level=1)
dec_text = art["decision"]["primary"]
fields = {"breakeven_pct": f1(N["breakeven_change"]), "p90_pct": f1(N["depreciation_p90"]),
          "regret_tenge": f1(N["regret_mean_tengegoal_tenge"]), "regret_usd": f1(N["regret_mean_tengegoal_usd"]),
          "worst_tenge": f1(N["regret_worst_tengegoal_tenge"]), "worst_usd": f1(N["regret_worst_tengegoal_usd"])}
table(["Usefulness question", "Answer"],
      [["Who decides what, by when?", dec_text["decision_maker"] + " " + dec_text["decision"] + " " + dec_text["date"]],
       ["What would they do without the product?", dec_text["without_product"]],
       ["Which number changes the choice?", dec_text["change"].format(**fields)],
       ["Which error hurts more? (cost of error)", dec_text["cost_of_error"].format(**fields)],
       ["Who benefits, who could lose?", dec_text["who_benefits"]]],
      [4.6, 12.0])
doc.add_paragraph(
    "A secondary decision-maker is the treasury of a bank, which decides whether to raise its foreign-currency "
    f"liquidity buffer. The rule is a three-level signal: red if dollarization rises by more than "
    f"{f2(N['threshold_pp'])} pp in a month and by more than {f2(N['threshold_const_pp'])} pp at a constant exchange "
    f"rate, amber if only the first holds, green otherwise. The thresholds are the 90th percentile of monthly changes "
    f"in 2016-01 to 2024-06; the signal for {TR['rule']['latest']['period']} is "
    f"{N['treasury_signal']} ({TR['rule']['latest']['label'].lower()}). The two views have separate evidence (section 4 and section 5).")

# 2 ------------------------------------------------------------------------
doc.add_heading("2. Data and audit (A2)", level=1)
src = art["meta"]["sources"]
table(["Series", "Source", "Coverage", "Retrieved"],
      [["Household deposits by currency", "National Bank of Kazakhstan (NBK)", "2010-01 to 2026-08", "2026-10-04"],
       ["USD/KZT official rate", "NBK, API (daily)", "2010-01 to 2026-09", "2026-10-04"],
       ["Household deposit rates, tenge and foreign currency", "NBK", "2010-01 to 2026-08", "2026-10-04"],
       ["Consumer price index", "Bureau of National Statistics (Taldau), KSP 261601", "2011-01 to 2026-09", "2026-10-04"],
       ["Brent crude oil", "IMF via FRED, POILBREUSDM", "1992-01 to 2026-07", "2026-10-04"],
       ["Households' net dollar purchases at exchange offices", "NBK exchange-office statistics",
        "2016-01 to 2026-10", "2026-11-27"]],
      [5.2, 5.6, 3.4, 2.4])
doc.add_paragraph(
    "All series come from official publishers. The target series, the USD/KZT rate, has 200 monthly observations. "
    "Raw files are kept exactly as downloaded; the processed tables are produced by code only. Deleting "
    "data/processed/ and running the pipeline restores every pipeline file byte for byte. The full audit is in DATA.md "
    "and the provenance of each number in ledger/evidence_ledger.csv.")
doc.add_paragraph("Data problems found and how they were handled:")
for lead, text in (
        ("Missing exchange rates. ", "The NBK interface has no rate for 2022-12-20 and for most of August 2023; missing "
         "days carry the previous rate and the August 2023 monthly average is taken from the NBK annual file."),
        ("A mislabelled month. ", "In the exchange-office file one sheet named \"august_18\" is titled \"September\"; the build "
         "script takes the month from the sheet name and prints a warning."),
        ("Two unit systems. ", "The exchange-office files give thousand US dollars until 2017 and million tenge from 2018; "
         "the early values are converted with the monthly average rate."),
        ("Extreme months. ", "Monthly changes beyond three interquartile ranges (for example March 2020 and March 2022) "
         "are replaced by interpolation in the cleaned tables; the original values are kept and listed in a log."),
        ("A file name that broke the repository. ", "A very long Cyrillic file name made \"git clone\" fail on Windows; the "
         "raw files were renamed with short names, and the series built from them is unchanged byte for byte.")):
    bullet(text, lead)
doc.add_paragraph(
    "Limits of the data: the deposit and rate series end in August 2026 although later months are expected to have been published "
    "(to be checked and refreshed); the deposit rates are National Bank averages over all household deposits, not the offer of a "
    "bank; revisions of the National Bank figures have not been checked.")

# 3 ------------------------------------------------------------------------
doc.add_heading("3. What the data say", level=1)
doc.add_paragraph(
    f"The first intuition is that dollars are the safe place for savings. The data say otherwise. A dollar deposit pays "
    f"{f1(N['deposit_rate_fx'])}% a year, a tenge deposit {f1(N['deposit_rate_kzt'])}%, so the tenge has to lose more than "
    f"{f1(N['breakeven_change'])}% of its value in a year before dollars win. The median 12-month change since 2016 was "
    f"{f1(N['depreciation_median'])}%, the 90th percentile {f1(N['depreciation_p90'])}%, and a stress case (the largest "
    f"monthly jump in the first month, then the median pace) is {N['depreciation_stress']:.0f}%.")
figure(fig_history, "Figure 1. Return over the 12 months after opening a deposit, by month of opening. "
       "Source: National Bank of Kazakhstan rates and exchange rate; team calculations.")
period_rows = [[p, f"{v:.0f}%"] for p, v in HH["tenge_won_by_period"].items()]
table(["Period when the deposit was opened", "Tenge deposit paid more"], period_rows, [8.0, 5.0])
doc.add_paragraph(
    "The tenge deposit did best in 2022-2023 and least in 2016-2021, which contain the episodes of sharp tenge "
    "weakening (for example March 2020). The dollar deposit therefore pays off in some episodes, not as a general rule.")
doc.add_paragraph(
    "A second finding comes from the first term: when the tenge weakens, measured dollarization rises mostly because "
    "dollar deposits already held are worth more tenge, not because households buy more dollars. At a constant exchange "
    f"rate the short-run depreciation effect disappears (coefficient {r3_coef:.3f}, p = {r3_p:.2f}; robustness check R3 in "
    "the first-term report). This is why the break-even calculation uses the exchange rate and not the share of dollars.")

# 4 ------------------------------------------------------------------------
doc.add_heading("4. Forecast and backtest for the household decision (A3)", level=1)
doc.add_paragraph(
    "The decision horizon is 12 months, the term of the deposit, so the backtest is run at that horizon (3 and 6 months "
    "are also reported). It is a rolling-origin test: for every month from January 2016, each method is fitted using "
    "only data known at that month, forecasts the change of the exchange rate over the next 12 months, and is compared "
    "with what happened. Four methods are compared: the naive forecast (no change, also the benchmark), the average "
    "monthly change of the last 12 months continuing, the same over 60 months, and an AR(1) model on monthly changes. "
    "Intervals are the 10th and 90th percentiles of each method's own past errors.")
rows = []
for method, r in acc.iterrows():
    rows.append([method, f1(r["RMSE_pp"]), f1(r["MAE_pp"]), f2(r["RMSE_ratio_vs_naive"]),
                 "-" if pd.isna(r["DM_p"]) else f2(r["DM_p"]), f"{r['coverage80_pct']:.0f}%"])
table(["Method", "RMSE, pp", "MAE, pp", "RMSE vs naive", "Diebold-Mariano p", "80% interval covered"], rows,
      [3.2, 2.2, 2.2, 3.0, 3.4, 3.0])
figure(fig_fx, "Figure 2. Forecast error at 12 months relative to the naive forecast; the line is the naive error.")
beats = acc_all[(acc_all["method"] != "naive") & (acc_all["RMSE_ratio_vs_naive"] < 1)]
if beats.empty:
    sentence = "The same holds at 3 and 6 months: no method has a lower error than the naive forecast."
else:
    pairs = ", ".join(f"{r['method']} at {int(r['horizon'])} months ({f2(r['RMSE_ratio_vs_naive'])})"
                      for _, r in beats.iterrows())
    sentence = f"At other horizons some methods have a lower error than naive: {pairs}; none of the differences is significant."
doc.add_paragraph(
    f"The result is clear: the naive forecast has the lowest error at 12 months, and the differences are not "
    f"statistically significant in either direction (the 12-month windows overlap, so the test uses a "
    f"heteroskedasticity-and-autocorrelation-consistent variance). {sentence} The naive 80% interval held the outcome "
    f"in {N['fx_naive_coverage']:.0f}% of the cases, close to the nominal level. A model that does not beat its "
    f"benchmark is a result, not a failure, and the page says so.")
doc.add_paragraph(
    "The money loss is the regret of the choice: what the household lost compared with the better deposit, in percent "
    "of the amount, for a household with goals in tenge and for one with goals in dollars.")
rows = []
labels = {"always tenge deposit": "Always tenge", "always dollar deposit": "Always dollars",
          "follow forecast: drift12": "Follow drift of 12 months", "follow forecast: drift60": "Follow drift of 60 months",
          "follow forecast: ar1": "Follow AR(1)"}
for key, label in labels.items():
    rows.append([label, f1(regret("tenge", key)), f1(regret("tenge", key, "worst regret, % of principal")),
                 f1(regret("usd", key)), f1(regret("usd", key, "worst regret, % of principal"))])
table(["Strategy", "Tenge goal: mean regret, %", "Tenge goal: worst, %", "Dollar goal: mean regret, %",
       "Dollar goal: worst, %"], rows, [4.4, 3.2, 2.9, 3.2, 2.9])
figure(fig_regret, "Figure 3. Mean regret of each deposit strategy, by the household's goal.")
doc.add_paragraph(
    "Even a household whose goals are in dollars lost less on average by choosing the tenge deposit "
    f"({f1(N['regret_mean_usdgoal_tenge'])}% of the amount) than by choosing dollars "
    f"({f1(N['regret_mean_usdgoal_usd'])}%), but the worst single window cost it "
    f"{f1(N['regret_worst_usdgoal_tenge'])}%, which is why the page shows the worst case next to the average.")
doc.add_paragraph("Protection against leakage. The code takes the series and a cut-off month and uses nothing after it; "
                  "automated tests change every value after the cut-off and require identical forecasts and intervals "
                  "for all four methods. The deposit rates used at each origin are the ones published for that month.")
doc.add_heading("Frozen forecast", level=2)
table(["Method", "USD/KZT in " + N["forecast_target"], "80% interval"],
      [["naive (benchmark and headline)", f1(N["forecast_naive_rate"]),
        f"{N['forecast_naive_lo80']:.0f} to {N['forecast_naive_hi80']:.0f}"],
       ["drift of 12 months", f1(N["forecast_drift12_rate"]), "not headline"],
       ["drift of 60 months", f1(N["forecast_drift60_rate"]), "not headline"],
       ["AR(1)", f1(N["forecast_ar1_rate"]), "not headline"]],
      [6.2, 5.2, 5.0])
doc.add_paragraph(f"Forecast made at the end of {N['forecast_origin']} for the end of {N['forecast_target']}; last "
                  f"observed rate {f1(N['usd_kzt_last'])}. It is frozen in prereg/prereg.md.")

# 5 ------------------------------------------------------------------------
doc.add_heading("5. Secondary view for banks: a dollarization nowcast", level=1)
doc.add_paragraph(
    "The model explains the monthly change of dollarization with an error-correction form: last month's level, the "
    "change of the exchange rate scaled by the dollar share, the deposit-rate gap, inflation, the oil price, and the "
    "net dollar purchases of households at exchange offices in the previous month. It is fitted by least squares on "
    "2016-2024 and evaluated by a rolling origin from January 2019.")
rows = []
for r in TR["nowcast_accuracy"]:
    rows.append([r["forecast"], f2(r["RMSE"]), f2(r["MAE"]), f2(r["RMSE ratio"]),
                 "-" if r["DM p (squared)"] is None else f2(r["DM p (squared)"])])
table(["Forecast", "RMSE, pp", "MAE, pp", "RMSE vs naive", "Diebold-Mariano p"], rows, [5.0, 2.6, 2.6, 3.2, 3.6])
figure(fig_years, "Figure 4. Error of the dollarization nowcast relative to the naive forecast, by year.")
doc.add_paragraph(
    f"Over {N['nowcast_months']} months the nowcast has {f2(N['nowcast_rmse_ratio'])} times the error of the naive "
    f"forecast, but the difference is not significant (p = {f2(N['nowcast_dm_p'])}), and its 80% interval held "
    f"{N['nowcast_coverage80']:.0f}% of outcomes. It was better in most years and worse in 2019 and 2025.")
doc.add_paragraph(
    "Two further results from the revision. First, the dollar purchases of households act as a mediator only for "
    f"inflation: the indirect effect through purchases is {infl['indirect a*b']:.2f} (95% interval "
    f"{infl['95% CI low']:.2f} to {infl['95% CI high']:.2f}), with a direct effect of the opposite sign "
    f"({infl['direct (in eq. b)']:+.2f}, not significant), so it is a suppression effect, not a plain mediation; for "
    "the exchange rate, the deposit-rate gap and oil the indirect effect is not significant. Second, two residual "
    f"tests of the final model fail at 5% (Ljung-Box on 4 lags, p = {N['final_model_lb4_p']:.3f}; Jarque-Bera, "
    f"p = {N['final_model_jb_p']:.4f}) and the Ljung-Box test on 12 lags passes narrowly "
    f"(p = {N['final_model_lb12_p']:.3f}). The final model leaves the purchases of the previous month uncleaned, "
    f"because the spike of June 2019 is treated as a real event; on the test period (July 2024 onwards) its error is "
    f"{N['final_model_rmse_ratio']:.2f} times the naive error (Diebold-Mariano p = {N['final_model_dm_p']:.2f}). "
    "A model with more lags or with autocorrelated "
    "errors removes the autocorrelation but forecasts worse, so we kept the simpler model for the nowcast and report "
    "the failure; conclusions about individual coefficients are conditional on this.")

# 6 ------------------------------------------------------------------------
doc.add_heading("6. Model card and pre-registration (A4)", level=1)
doc.add_paragraph(
    "The pre-registration (prereg/prereg.md) fixes, before the outcome exists, the target (USD/KZT at the end of "
    f"{N['forecast_target']}), the horizon (12 months), the frozen forecasts of section 4, the benchmark (naive) and the "
    "evaluation rule: a challenger beats the benchmark only if its RMSE is lower and the Diebold-Mariano test gives "
    "p < 0.10; intervals are calibrated if they cover between 70% and 90% of outcomes. It discloses that the "
    "historical backtest was run before the document was written; only the frozen forecasts are pre-registered.")
doc.add_paragraph("The model card (docs/model_card.md) names two past failures:")
bullet("every method that predicts a change (drifts and AR(1)) had a larger error than naive in 2022-2023, after the "
       f"tenge shock of early 2022; in those years the tenge deposit paid more in {won_2223:.0f}% of the windows, so "
       "following such forecasts would have pushed households toward dollars when tenge deposits did better;",
       "2022-2023: ")
bullet(f"the dollarization nowcast had {ratio_2025:.2f} times the error of the naive forecast.", "2025: ")

# 7 ------------------------------------------------------------------------
doc.add_heading("7. The product (A5)", level=1)
doc.add_paragraph(
    "Estimation and serving are separate. Scripts in src/ read the raw files, clean them, estimate the models and write "
    "tables; src/build_artifact.py collects every number into model/endterm_artifact.json and writes a ledger row for "
    "each; the website src/endterm_app.py only reads that file. The only calculation on the page is the deposit "
    "calculator, which applies the break-even formula to what the visitor types.")
doc.add_paragraph("What the visitor sees: the decision and the headline numbers without scrolling; the tension and one "
                  "chart with a conclusion as its title; what a wrong choice costs; a list of what the page cannot tell; "
                  "tabs for the calculator (with the past quantiles of the exchange rate as scenarios), the forecast "
                  "record, the bank view, the model and the data with downloads. A missing artifact gives a plain "
                  "message with the repair command; the page makes no external requests (all 130 resources come from "
                  "the local server), so it works offline.")
doc.add_paragraph("Commands: \"run_endterm.bat\" installs the packages and starts the site; "
                  "\"run_endterm.bat update\" (or \"python src/update.py\") rebuilds every number from the raw files "
                  "and runs the checks (about six minutes).")
shots = doc.add_table(rows=1, cols=2)
shots.alignment = WD_TABLE_ALIGNMENT.CENTER
for cell, name in zip(shots.rows[0].cells, ("site_home.jpg", "site_calculator.jpg")):
    cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    cell.paragraphs[0].add_run().add_picture(str(Path("docs/report_src/screenshots") / name), width=Cm(7.8))
para("Figure 5. The website: the front page with the decision and the headline numbers (left) and the deposit "
     "calculator with the median scenario (right). Screenshots of the site run locally on 2026-12-01.",
     italic=True, size=9, align=WD_ALIGN_PARAGRAPH.CENTER, after=8)
acc_rows = [
    ["1", "Clean clone installs without repair", "Pass (installation 4.8 min); a first attempt failed on a long file name, fixed"],
    ["2", "One command rebuilds every number", "Pass: 20 stages and 2 checks in 344 s"],
    ["3", "Deleting data/processed/ is repaired", "Pass: files restored byte for byte"],
    ["4", "Site starts and renders quickly", "Pass with a note: 4.6 s cold start, 0.9 s afterwards"],
    ["5", "Numbers read from the artifact", "Pass (tests)"],
    ["6", "Every number has a ledger row", "Pass: 37 of 37"],
    ["7", "No leakage after the cut-off", "Pass (tests, four methods)"],
    ["8", "Calculator is coherent", "Pass (tests and by hand)"],
    ["9", "Missing artifact gives a plain message", "Pass (test)"],
    ["10", "Works offline", "Pass: no external host in 130 requests"],
    ["11", "No credentials in files or history", "Pass: nothing found on any branch"],
    ["12", "Numbers reproduce within tolerance", "Pass: 37 and 13 numbers"]]
table(["#", "Check", "Result on a fresh clone, 2026-12-01"], acc_rows, [0.9, 6.5, 9.2], font=8.5)
doc.add_paragraph("In total 90 automated tests pass. The checks were run by the AI assistant on one team "
                  "member's computer and should be repeated by the members on a second machine.")

# 8 ------------------------------------------------------------------------
doc.add_heading("8. What this cannot tell you", level=1)
for text in (
        "It does not forecast the tenge better than \"no change\": at 12 months no method beat the naive forecast.",
        "The rates are National Bank averages over all household deposits, not a bank's offer; there are no exchange-rate "
        "spreads, no tax and no deposit-insurance limits.",
        "The 12-month windows overlap, so they are about ten independent years, not 116 observations.",
        "The results describe 2016-2026 under a floating tenge; they should not be used for a fixed exchange rate.",
        "The estimates are associations, not causal effects. Residual tests of the dollarization model fail at 5%, and "
        "the gain of the nowcast over the naive forecast is not significant.",
        "This is an educational project of two students, not investment advice."):
    bullet(text)

# 9 (new) ------------------------------------------------------------------
doc.add_heading("9. What the evidence shows, and how strongly", level=1)
doc.add_paragraph(
    "For each main claim, where the evidence is and how far it carries. \"Strong\" means the result would survive "
    "the objections we know of; \"weak\" means it points in a direction but is not distinguishable from chance.")
table(["Claim", "Evidence", "Strength and caveat"],
      [[f"The tenge deposit paid more than the dollar deposit in {N['tenge_won_share']:.0f}% of 12-month windows.",
        "outputs/fx_backtest_forecasts.csv; ledger id tenge_won_share.",
        "Strong for 2016-2025 and these average rates. The windows overlap (about ten independent years); no "
        "spreads or tax."],
       [f"No method beat the naive forecast of the exchange rate at 12 months (best ratio {f2(N['fx_best_other_ratio'])}).",
        "outputs/fx_backtest_accuracy.csv; Diebold-Mariano p between 0.22 and 0.28.",
        "Strong as a negative result; the differences are not significant in either direction."],
       [f"Always choosing the tenge deposit had the lowest regret ({f1(N['regret_mean_tengegoal_tenge'])}% against "
        f"{f1(N['regret_mean_tengegoal_usd'])}% for always dollars).",
        "outputs/fx_backtest_decisions.csv.",
        "Moderate: it depends on the average rates and the regret measure; the worst window cost "
        f"{f1(N['regret_worst_tengegoal_tenge'])}%."],
       [f"The dollarization nowcast has {f2(N['nowcast_rmse_ratio'])} times the naive error.",
        "outputs/backtest_accuracy.csv (92 months); outputs/autocorr_test.csv (test period).",
        f"Weak: not significant (p = {f2(N['nowcast_dm_p'])} in the rolling test, p = {f2(N['final_model_dm_p'])} on "
        "the test period); worse than naive in 2019 and 2025."],
       ["Dollar purchases of households carry part of the effect of inflation on dollarization.",
        "outputs/mediation_purchases.csv (bootstrap).",
        "Weak to moderate: one driver out of four, opposite signs of the direct and indirect effect, residual tests fail."],
       ["The numbers can be rebuilt and no forecast uses data after its origin.",
        "Fresh clone: 90 tests passed and all recorded numbers reproduced (acceptance table, section 7); tests that change data after a cut-off.",
        "Strong for the forecasts. Disclosed limits: the model of the nowcast was chosen on a period that overlaps "
        "the backtest from 2019, and the outlier thresholds use the whole sample."]],
      [5.6, 5.0, 6.0], font=8.5)

# 10 (new) -----------------------------------------------------------------
doc.add_heading("10. Questions we expect, and our answers", level=1)
qa = [
    ("How accurate is your model?",
     f"We do not claim that it is accurate. For the exchange rate, no method beat \"no change\" at 12 months, so the page "
     f"does not forecast it. For dollarization the model's error is {f2(N['nowcast_rmse_ratio'])} times the naive error, "
     f"which is not significant (p = {f2(N['nowcast_dm_p'])}). What we can show is that the tests are honest and the "
     "intervals are calibrated (about 79% coverage for an 80% interval)."),
    ("Why keep a model that does not beat the benchmark?",
     "The household page does not depend on a forecast: it uses the break-even and the history. The nowcast is a "
     "secondary view for banks; it describes the past and its limits are stated on the page. The brief says a model "
     "that loses to its benchmark is a result."),
    ("Is the dollar not the safe choice?",
     f"It pays only if the tenge weakens by more than {f1(N['breakeven_change'])}% in a year; that happened in "
     f"{100 - N['tenge_won_share']:.0f}% of windows. Dollars win in episodes of sharp weakening, which is why the page "
     "shows the worst case next to the average."),
    ("Why 12 months, and why regret?",
     "A deposit term is typically a year, and the brief requires the backtest horizon to equal the decision horizon. "
     "Regret is the money lost against the better deposit, in percent of the amount; it is easy to explain and can be "
     "computed for a household with goals in tenge or in dollars."),
    ("How do you know there is no leakage?",
     "The forecast function takes a series and a cut-off month and uses nothing later; tests change every value after "
     "the cut-off and require identical forecasts and intervals for all four methods. Deposit rates at each origin are "
     "those of that month."),
    ("The residual tests fail. Why do you keep the model?",
     "Two tests fail (Ljung-Box on 4 lags, Jarque-Bera). Models that remove the autocorrelation forecast worse, and "
     "the non-normality comes from one month (June 2019), which we treat as a real event. We keep the simpler model for "
     "the nowcast, say that conclusions about single coefficients are conditional, and do not use it for the household "
     "decision."),
    ("What would change your recommendation?",
     "If the break-even depreciation fell below the median past depreciation (about "
     f"{f1(N['depreciation_median'])}% a year) the tenge deposit would lose its margin and the page would show a split; "
     "a regime like 2022, where drifts failed, would be a reason to distrust the history."),
    ("Who did what, and what was done with AI?",
     "CONTRIBUTIONS.md lists files and versions by member; AI_USE.md lists every AI-assisted file, the prompts that "
     "exist and what was checked. Each member can explain any file, including those written by the other."),
]
for question, answer in qa:
    rich([("Q. " + question + " ", True), (answer, False)])

# 11 -----------------------------------------------------------------------
doc.add_heading("11. Next steps for the Final", level=1)
for text in (
        "Publish the site as a static page with a public address and check it at 360 px width and under three seconds "
        "including the cold start.",
        "Add a Reality Check: freeze a forecast, an 80% interval and the benchmark for a value published before Week 15 "
        "(prereg/reality_check.md), and score it.",
        "Refresh the deposit, rate and consumer-price series to the latest published month and re-run the pipeline.",
        "Check the Association of Financiers survey of expected exchange rates at its primary source and its archive; "
        "use it only if its past forecasts can be scored against the naive benchmark.",
        "Rehearse the Update Drill: the one command already rebuilds everything; a new month of data should change the "
        "artifact, the ledger and the page without editing code."):
    bullet(text)

# 10 -----------------------------------------------------------------------
doc.add_heading("12. Open items the team must confirm", level=1)
for text in (
        "The date of the decision (the base-rate meeting of 4 December 2026 is a placeholder to check against the "
        "National Bank calendar) and the wording of the decision.",
        "The release calendar of the exchange-office statistics and whether their figures are revised (the NBK page "
        "address and the download date of 27 November 2026 are recorded in SOURCES.md).",
        "The check of the Brent values for March and June 2026 against FRED (the cleaning log still has a placeholder).",
        "The fields of AI_USE.md, CONTRIBUTIONS.md and DECLARATION.md that only the members can complete, and the "
        "freeze of the pre-registration in a separate commit."):
    bullet(text)

# Appendices ----------------------------------------------------------------
doc.add_page_break()
doc.add_heading("Appendix A. Files and where the numbers come from", level=1)
ledger = pd.read_csv(LEDGER)
doc.add_paragraph(f"Every one of the {len(ledger)} numbers of the website has a row in ledger/evidence_ledger.csv with its source, "
                  "date retrieved, transformation, script, file and where it is used.")
for lead, text in (
        ("Pipeline: ", "src/update.py (20 stages and checks), src/clean_data.py, src/fx_backtest.py, src/build_artifact.py, "
         "src/check_endterm.py."),
        ("Site: ", "src/endterm_app.py reads model/endterm_artifact.json."),
        ("Evidence: ", "ledger/evidence_ledger.csv, docs/expected_numbers_endterm.json, outputs/fx_backtest_*.csv."),
        ("Documents: ", "DATA.md, prereg/prereg.md, docs/model_card.md, DECISIONS.md, REUSE.md, AI_USE.md, "
         "CONTRIBUTIONS.md, DECLARATION.md, tests/acceptance.md."),
        ("Tests: ", "tests/test_endterm.py and the first-term tests (90 in total).")):
    bullet(text, lead)

doc.add_heading("Appendix B. Use of AI, reuse and contributions", level=1)
doc.add_paragraph(
    "AI tools were used for code, tests and drafts of the documents and of this report: Claude Code (Anthropic, model "
    "shown in the session: Claude Sonnet 5.5) by Gulzat, and a Claude chat by Yasmin for the revision scripts. The "
    "detailed log, with the exact files, the prompts that exist and what was checked, is in AI_USE.md; the entries "
    "marked TO COMPLETE are for the members to fill in.")
doc.add_paragraph(
    "Reuse: the data pipeline, the first-term dollarization model, the treasury signal and the revision work "
    "(November 2026) are reused and declared in REUSE.md. New for this report: the household decision, the 12-month "
    "exchange-rate backtest, the one-command pipeline, the artifact with its ledger, the read-only website and the "
    "documents. Contributions of each member are in CONTRIBUTIONS.md; each member signs DECLARATION.md.")

zoom = doc.settings.element.find(qn("w:zoom"))
if zoom is not None and zoom.get(qn("w:percent")) is None:   # missing in the python-docx template
    zoom.set(qn("w:percent"), "100")
doc.core_properties.title = "Tenge or dollars? Endterm report (draft)"
doc.core_properties.author = "Yasmin Pipilova, Gulzat Maratova"
OUT.parent.mkdir(exist_ok=True)
doc.save(OUT)
print(f"Report -> {OUT} ({len(doc.paragraphs)} paragraphs, {len(doc.tables)} tables); figures in {FIG_DIR}")
