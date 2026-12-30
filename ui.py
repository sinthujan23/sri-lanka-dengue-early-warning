"""Shared parts of the app: data loading, design rules and page elements."""
import json
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
from districts import DISTRICTS  # noqa: E402
from features import build, load  # noqa: E402
from forecast import forecast, load_model, reasons  # noqa: E402

NAMES = list(DISTRICTS)
HOME = "Trincomalee"

# Colour rules: risk colours are used only for risk. In charts, dark = real cases, blue = forecast.
INK, MUTED, LINE, FORECAST = "#15211f", "#54635f", "#e3eae8", "#1f6fd0"
RISK = {
    "High": dict(sign="▲", text="#a8231f", tint="#fbeae9", map="#c2332e"),
    "Medium": dict(sign="◆", text="#8a5200", tint="#fdf1d8", map="#f0b429"),
    "Low": dict(sign="●", text="#1c6b3c", tint="#e4f2e9", map="#cfe5d8"),
}
FEVER = ("medical_services", "Fever for two days or more? See a doctor.",
         "Do not take aspirin or ibuprofen. They can make bleeding worse.")
ACTIONS = {
    "High": [("water_drop", "Empty standing water today.", "Check pots, tyres, gutters, coconut shells and tanks."),
             ("shield", "Avoid bites during the day.", "Use repellent, long sleeves and nets, also for children."), FEVER],
    "Medium": [("water_drop", "Check for standing water this week.", "Mosquitoes can breed in a bottle cap of water."),
               ("groups", "Clean up together.", "Ask neighbours, schools and shops to check too."), FEVER],
    "Low": [("event_repeat", "Keep a weekly water check.", "Ten minutes a week stops most breeding at home."),
            ("visibility", "Look again next week.", "Low risk does not mean no risk."), FEVER],
}

CSS = """<style>
.stApp, [data-testid="stMain"] {background: #f5f7f6;}
[data-testid="stHeader"] {background: #fff; border-bottom: 1px solid #d5dedb;}
[data-testid="stExpandSidebarButton"], [data-testid="stSidebar"], [data-testid="stLayoutWrapper"]:has(> .st-key-phone_menu) {display: none !important;}
@media (max-width: 767px) {[data-testid="stLayoutWrapper"]:has(> .st-key-phone_menu) {display: flex !important;}
  .st-key-phone_menu {gap: 1rem .4rem !important; margin-bottom: 1rem;} .st-key-phone_menu > div {width: auto !important; height: auto !important;}
  .st-key-phone_menu a {background: #fff; border: 1px solid #d5dedb; border-radius: 8px; padding: .5rem .6rem; margin: 0; line-height: 1.3;}
  .st-key-phone_menu a p {font-size: .875rem; line-height: 1.4; color: #15211f;}}
.block-container {max-width: 1120px; padding-top: 5.5rem; padding-bottom: 3rem;}
h1 {font-size: 2rem !important; font-weight: 700 !important; letter-spacing: -.015em; line-height: 1.2 !important; padding: 0 0 .25rem !important; text-wrap: balance;}
h2 {font-size: 1.2rem !important; font-weight: 650 !important; padding: 0 0 .6rem !important;}
.st-key-answer, .st-key-panel, [class*="st-key-card"] {background: #fff; border-radius: 12px; padding: 1.5rem;}
.lead {font-size: 1.06rem; line-height: 1.55; color: #33423e; max-width: 62ch; margin: 0;}
.note {font-size: .875rem; line-height: 1.5; color: #54635f; margin: 0; max-width: 75ch;}
.eyebrow {font-size: .9rem; color: #54635f; margin: 0 0 .6rem;}
.answer {font-size: 2.1rem; font-weight: 700; letter-spacing: -.02em; line-height: 1.15; margin: 0 0 .6rem; color: #15211f; text-wrap: balance;}
.badge {display: inline-flex; align-items: center; gap: .4em; padding: .18em .65em; border-radius: 6px; white-space: nowrap;}
.scale {margin: 2.2rem 0 0; position: relative;}
.scale .zones {display: flex; gap: 3px; height: 10px;}
.scale .zones span:first-child {border-radius: 5px 0 0 5px;} .scale .zones span:last-child {border-radius: 0 5px 5px 0;}
.scale .names {display: flex; gap: 3px; font-size: .84rem; color: #54635f; margin-top: .45rem;}
.scale .names .on {color: #15211f; font-weight: 650;}
.scale .pin {position: absolute; top: -1.9rem; transform: translateX(-50%); font-weight: 700; font-size: 1.05rem; text-align: center;}
.scale .pin::after {content: ""; display: block; width: 3px; height: 20px; background: #15211f; margin: 1px auto 0; border-radius: 2px;}
.facts {display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 1rem 1.5rem; margin: .25rem 0 0; padding-top: 1.2rem; border-top: 1px solid #e3eae8;}
.facts dt {font-size: .875rem; color: #54635f; line-height: 1.35;} .facts dd {font-size: 1.7rem; font-weight: 650; margin: 0 0 .1rem; line-height: 1.2;}
.facts > div {display: flex; flex-direction: column-reverse; justify-content: flex-end;}
.drivers {display: grid; gap: .85rem; margin-top: .4rem;} .drivers .ends {display: flex; justify-content: space-between; font-size: .84rem; color: #54635f;}
.drivers .name {font-size: .93rem; margin-bottom: .25rem;} .drivers .track {position: relative; height: 10px; background: #f0f4f2; border-radius: 5px;}
.drivers .track::before {content: ""; position: absolute; left: 50%; top: -3px; bottom: -3px; width: 1px; background: #9aa8a4;}
.drivers .bar {position: absolute; top: 0; bottom: 0; border-radius: 5px;}
.legend {display: flex; flex-wrap: wrap; gap: .5rem 1.25rem; font-size: .93rem; margin: .2rem 0 0;}
.legend i {display: inline-block; width: 14px; height: 14px; border-radius: 4px; margin-right: .45rem; vertical-align: -2px; border: 1px solid rgba(21,33,31,.18);}
.st-key-actions p {position: relative; padding-left: 2rem;}
.st-key-actions p > span:first-child {position: absolute; left: 0; top: .1rem; font-size: 1.3rem; color: #0f4f4c;}
.scores {overflow-x: auto;} .scores table {width: 100%; border-collapse: collapse; font-size: .95rem; font-variant-numeric: tabular-nums;}
.scores th, .scores td {text-align: right; padding: .6rem .5rem; border-bottom: 1px solid #e3eae8; font-weight: 400;} .scores thead th {color: #54635f; font-size: .875rem;}
.scores th:first-child {text-align: left; padding-left: 0;} .scores tr:last-child > * {font-weight: 700; border-bottom: 0;}
.steps {display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 1.5rem; margin: 0 0 .25rem;} .steps b {display: block; margin-bottom: .25rem;} .steps p {margin: 0; color: #33423e; line-height: 1.5; font-size: .96rem;}
[data-testid="stExpander"] details {background: #fff;}
footer.app {border-top: 1px solid #d5dedb; margin-top: 2rem; padding-top: 1rem;}
@media (max-width: 640px) {h1 {font-size: 1.6rem !important;} .answer {font-size: 1.6rem;} .st-key-answer, .st-key-panel, [class*="st-key-card"] {padding: 1.1rem;}
  .facts {grid-template-columns: repeat(3, 1fr); gap: .75rem;} .facts dd {font-size: 1.4rem;} .facts dt {font-size: .82rem;}
  .st-key-answer [data-testid="stHorizontalBlock"] {gap: 1.75rem;}
  .st-key-panel [data-testid="stHorizontalBlock"] {flex-wrap: nowrap; gap: .75rem;} .st-key-panel [data-testid="stColumn"] {min-width: 0; flex: 1 1 0;}
  .scores table {font-size: .8rem;} .scores thead th {font-size: .72rem;} .scores th, .scores td {padding: .55rem .25rem;}}
</style>"""


# ---------- data ----------
@st.cache_resource(show_spinner="Loading the model")
def get_model():
    return load_model()


@st.cache_data
def get_data():
    return load()


@st.cache_data(show_spinner="Making the forecast")
def get_forecast():
    return forecast(get_model(), get_data())


@st.cache_data
def get_alert_history():
    """The alert level of each of the last 52 weeks and the next two, for every district."""
    d = get_data()
    table, _ = build(d[d.week_start >= d.week_start.max() - pd.Timedelta(days=int(6.6 * 366))])
    return table[["district", "target_week", "alert_level"]].groupby("district", observed=True).tail(54)


@st.cache_data
def get_tests():
    tests = pd.read_csv(ROOT / "models" / "test_predictions.csv", parse_dates=["week_start", "target_week"])
    return tests, json.loads((ROOT / "models" / "metrics.json").read_text())


@st.cache_data
def get_shapes():
    """The outline of each district as x and y lists, with a gap (None) between separate parts such as islands."""
    outlines = {}
    for f in json.loads((ROOT / "data" / "geo" / "districts.geojson").read_text())["features"]:
        parts = f["geometry"]["coordinates"] if f["geometry"]["type"] == "MultiPolygon" else [f["geometry"]["coordinates"]]
        x, y = [], []
        for part in parts:
            x += [p[0] for p in part[0]] + [None]
            y += [p[1] for p in part[0]] + [None]
        outlines[f["properties"]["district"]] = (x[:-1], y[:-1])
    return outlines


# ---------- text helpers ----------
def week_text(start):
    end = start + pd.Timedelta(days=6)
    first = f"{start.day}" if start.month == end.month else f"{start.day} {start:%B}"
    return f"{first} to {end.day} {end:%B}"


def html(text):
    st.html(text)


def lead(text):
    html(f"<p class='lead'>{text}</p>")


def note(text):
    html(f"<p class='note'>{text}</p>")


def badge(risk):
    r = RISK[risk]
    return f"<span class='badge' style='color:{r['text']};background:{r['tint']}'><span aria-hidden='true'>{r['sign']}</span>{risk} risk</span>"


def pick_district(page):
    """District chooser. The choice is remembered when the user opens another page."""
    current = st.session_state.get("district", HOME)
    choice = st.selectbox("District", NAMES, index=NAMES.index(current), key=f"pick_{page}")
    st.session_state["district"] = choice
    return choice


# ---------- page elements ----------
def risk_scale(p, cut):
    zones = [("Low", cut / 2), ("Medium", cut / 2), ("High", 1 - cut)]
    now = "High" if p >= cut else "Medium" if p >= cut / 2 else "Low"
    cells = "".join(f"<span style='width:{w * 100:.1f}%;background:{RISK[n]['map']}'></span>" for n, w in zones)
    names = "".join(f"<span style='width:{w * 100:.1f}%' class='{'on' if n == now else ''}'>{n}</span>" for n, w in zones)
    left = min(max(p, 0.03), 0.97) * 100
    html(f"<div class='scale' role='img' aria-label='Outbreak chance {p:.0%}, {now} risk'>"
         f"<div class='pin' style='left:{left:.1f}%'>{p:.0%}</div><div class='zones'>{cells}</div><div class='names'>{names}</div></div>")


def answer(row, cut):
    known = row.week_start + pd.Timedelta(days=6)
    html(f"<p class='eyebrow'>Forecast for {week_text(row.target_week)}, from case reports up to {known.day} {known:%B}</p>"
         f"<p class='answer' role='heading' aria-level='2'>{row.district}: {badge(row.risk)}</p>"
         f"<p class='lead'>There is a {row.probability:.0%} chance that dengue cases will be above the alert level for this district.</p>")
    risk_scale(row.probability, cut)
    html(f"<dl class='facts'><div><dt>expected cases that week</dt><dd>{row.expected_cases:.0f}</dd></div>"
         f"<div><dt>cases in the latest week</dt><dd>{row.cases_now:.0f}</dd></div>"
         f"<div><dt>alert level, in cases a week</dt><dd>{row.alert_level:.0f}</dd></div></dl>")


def actions(risk):
    st.header("What to do now", anchor=False)
    with st.container(key="actions"):
        for icon, title, text in ACTIONS[risk]:
            st.markdown(f":material/{icon}: **{title}**  \n{text}")


def drivers(model_row):
    st.header("What is behind this forecast", anchor=False)
    why = reasons(get_model(), model_row)
    top = max(why.abs().max(), 0.5)
    rows = ""
    for name, v in why.items():
        width = max(abs(v) / top * 50, 0.8)
        side = f"left:50%;background:{RISK['High']['map']}" if v > 0 else f"right:50%;background:{FORECAST}"
        rows += (f"<div><div class='name'>{name}</div><div class='track' role='img' "
                 f"aria-label='{'raises' if v > 0 else 'lowers'} the risk'><div class='bar' style='width:{width:.1f}%;{side}'></div></div></div>")
    html(f"<div class='drivers'><div class='ends'><span>Lowers the risk</span><span>Raises the risk</span></div>{rows}</div>")


def style(fig, height=330):
    fig.update_layout(
        height=height, margin=dict(l=0, r=8, t=34, b=0), plot_bgcolor="white", paper_bgcolor="white", hovermode="x unified",
        font=dict(family="Public Sans, sans-serif", color=INK, size=13), legend=dict(orientation="h", y=1.14, x=0, title=None),
        hoverlabel=dict(bgcolor="white", bordercolor=LINE), dragmode=False)
    fig.update_xaxes(showgrid=False, linecolor=LINE, tickfont_color=MUTED, tickformat="%b\n%Y", nticks=7, tickangle=0, hoverformat="Week of %d %b %Y", fixedrange=True)
    fig.update_yaxes(gridcolor=LINE, zeroline=False, tickfont_color=MUTED, rangemode="tozero", fixedrange=True, nticks=5)
    return fig


def show(fig, key):
    st.plotly_chart(fig, width="stretch", key=key, config={"displayModeBar": False})


def real_line(x, y):
    return go.Scatter(x=x, y=y, name="Real cases", mode="lines", line=dict(color=INK, width=2), hovertemplate="%{y:.0f}")


def alert_line(x, y):
    return go.Scatter(x=x, y=y, name="Alert level", mode="lines", line=dict(color="#8b9a96", width=1.5, dash="dot"), hovertemplate="%{y:.0f}")


def hover_text(row):
    return f"<b>{row.district}</b><br>{row.risk} risk, {row.probability:.0%} chance<br>Expected cases: {row.expected_cases:.0f}"


def phone_menu(pages, current):
    """Page links that stay visible on small screens, where the top menu does not fit."""
    spot = f".st-key-phone_menu > div:nth-child({[p.title for p in pages].index(current.title) + 1}) a"
    html(f"<style>{spot} {{background: #0f4f4c; border-color: #0f4f4c;}} {spot} p {{color: #fff; font-weight: 600;}}</style>")
    with st.container(key="phone_menu", horizontal=True):
        for page in pages:
            st.page_link(page)


def footer():
    html(f"<footer class='app'><p class='note'>Student project. It does not replace advice from the Ministry of Health or a doctor. "
         f"Case data up to {get_data().week_end.max():%d %B %Y}, from the Epidemiology Unit and the National Dengue Control Unit. "
         f"Weather from NASA POWER.</p></footer>")
