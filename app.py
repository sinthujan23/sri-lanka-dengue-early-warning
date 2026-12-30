"""Dengue early warning for Sri Lanka. Run with: streamlit run app.py"""
import json
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from districts import DISTRICTS  # noqa: E402
from features import load  # noqa: E402
from forecast import forecast, load_model, reasons, risk_level, what_if  # noqa: E402

BLUE, ORANGE, INK, GREY, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
RISK = {"High": ("#dc3c3d", "▲"), "Medium": ("#fbb315", "◆"), "Low": ("#0aac23", "●")}
ADVICE = {
    "High": "Clear standing water now, use mosquito nets and repellent, and see a doctor early for any fever.",
    "Medium": "Check your home and garden for standing water every week, and watch for fever.",
    "Low": "Keep up the weekly check for standing water. Low risk does not mean no risk.",
}

st.set_page_config(page_title="Dengue early warning - Sri Lanka", page_icon="🦟", layout="wide")


@st.cache_resource
def get_model():
    return load_model()


@st.cache_data
def get_data():
    return load()


@st.cache_data
def get_forecast():
    return forecast(get_model(), get_data())


@st.cache_data
def get_tests():
    p = pd.read_csv(ROOT / "models" / "test_predictions.csv", parse_dates=["week_start", "target_week"])
    return p, json.loads((ROOT / "models" / "metrics.json").read_text())


def style(fig, height=340, y_title=None):
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=30, b=10), plot_bgcolor="white", paper_bgcolor="white",
        font=dict(color=INK, size=13), hovermode="x unified",
        legend=dict(orientation="h", y=1.12, x=0, title=None))
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont_color=GREY)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont_color=GREY, title=y_title, rangemode="tozero")
    return fig


def week_text(start):
    end = start + pd.Timedelta(days=6)
    return f"{start.day} {start:%b} to {end.day} {end:%b %Y}"


def show_result(row, model_row):
    color, icon = RISK[row.risk]
    st.markdown(
        f"<div style='border-left:8px solid {color};padding:10px 18px;background:#fafafa;border-radius:4px'>"
        f"<div style='color:{GREY}'>{row.district}, week of {week_text(row.target_week)}</div>"
        f"<div style='font-size:2rem;font-weight:700;color:{INK}'>"
        f"<span style='color:{color}'>{icon}</span> {row.risk} risk</div>"
        f"<div style='color:{INK}'>{ADVICE[row.risk]}</div></div>", unsafe_allow_html=True)
    st.write("")
    a, b, c, e = st.columns(4)
    a.metric("Chance of an outbreak", f"{row.probability:.0%}")
    b.metric("Expected cases that week", f"{row.expected_cases:.0f}",
             f"{row.expected_cases - row.cases_now:+.0f} from now", delta_color="inverse")
    c.metric("Cases in the latest week", f"{row.cases_now:.0f}")
    e.metric("Alert level", f"{row.alert_level:.0f}",
             help="75th percentile of the same time of year in the last 5 years, and never below 10.")

    why = reasons(get_model(), model_row)
    why = why[why.abs() >= 0.05]
    st.markdown("**Why?**")
    for name, value in why.items():
        size = "strongly" if abs(value) >= 1 else "somewhat" if abs(value) >= 0.3 else "slightly"
        st.markdown(f"- {name}: {'raises' if value > 0 else 'lowers'} the risk {size}")


data, model = get_data(), get_model()
newest, newest_rows = get_forecast()
names = list(DISTRICTS)

st.title("🦟 Dengue early warning for Sri Lanka")
st.caption(f"Predicts whether a district will be above its dengue alert level two weeks ahead. "
           f"Data up to {data.week_end.max():%d %B %Y}.")
PAGES = ["My district", "Enter your own numbers", "All districts", "Was it right?", "About the model"]
page = st.radio("Page", PAGES, horizontal=True, label_visibility="collapsed")
st.divider()

if page == PAGES[0]:
    district = st.selectbox("District", names, index=names.index("Trincomalee"), key="one")
    i = newest.index[newest.district == district][0]
    show_result(newest.loc[i], newest_rows.loc[[i]])

    st.subheader("Last 12 months")
    h = data[(data.district == district)].tail(52)
    r = newest.loc[i]
    fig = go.Figure()
    fig.add_scatter(x=h.week_start, y=h.cases, name="Reported cases", mode="lines",
                    line=dict(color=BLUE, width=2), hovertemplate="%{y:.0f}")
    fig.add_scatter(x=[r.target_week], y=[r.expected_cases], name="Expected", mode="markers",
                    marker=dict(color=ORANGE, size=12, line=dict(color="white", width=2)),
                    hovertemplate="%{y:.0f}")
    fig.add_hline(y=r.alert_level, line=dict(color=GREY, width=1, dash="dash"),
                  annotation_text="Alert level for the predicted week", annotation_font_color=GREY)
    st.plotly_chart(style(fig, y_title="Cases per week"), width="stretch")

elif page == PAGES[1]:
    st.write("Change the latest numbers and see how the forecast changes. The boxes start with the newest data.")
    district = st.selectbox("District", names, index=names.index("Trincomalee"), key="try")
    h = data[data.district == district].tail(4)
    with st.form("inputs"):
        labels = [f"Week of {d.day} {d:%b}" for d in h.week_start]
        st.markdown("**Dengue cases reported**")
        cases = [c.number_input(l, 0, 5000, int(v) if pd.notna(v) else 0, key=f"c{district}{l}")
                 for c, l, v in zip(st.columns(4), labels, h.cases)]
        st.markdown("**Rainfall (mm in the week)**")
        rain = [c.number_input(l, 0.0, 1000.0, float(v), step=5.0, key=f"r{district}{l}")
                for c, l, v in zip(st.columns(4), labels, h.rain_mm)]
        go_button = st.form_submit_button("Predict", type="primary")
    if go_button:
        result, rows = what_if(model, data, district, cases, rain)
        show_result(result.iloc[0], rows.iloc[[0]])

elif page == PAGES[2]:
    counts = newest.risk.value_counts()
    st.markdown(f"**Week of {week_text(newest.target_week.iloc[0])}:** " + ", ".join(
        f"{RISK[k][1]} {counts.get(k, 0)} {k.lower()}" for k in RISK))
    left, right = st.columns([1, 1])
    fig = go.Figure()
    for level, (color, _) in RISK.items():
        s = newest[newest.risk == level]
        fig.add_scattermap(
            lat=[DISTRICTS[n][0] for n in s.district], lon=[DISTRICTS[n][1] for n in s.district],
            name=f"{level} risk", mode="markers", marker=dict(size=18, color=color),
            text=s.district, customdata=s[["probability", "expected_cases"]],
            hovertemplate="<b>%{text}</b><br>Outbreak chance %{customdata[0]:.0%}"
                          "<br>Expected cases %{customdata[1]:.0f}<extra></extra>")
    fig.update_layout(height=620, margin=dict(l=0, r=0, t=0, b=0), legend=dict(x=0.01, y=0.99, bgcolor="white"),
                      map=dict(style="carto-positron", center=dict(lat=7.85, lon=80.7), zoom=6.3))
    left.plotly_chart(fig, width="stretch")
    view = newest.sort_values("probability", ascending=False)
    right.dataframe(pd.DataFrame({
        "District": view.district.astype(str), "Risk": [f"{RISK[x][1]} {x}" for x in view.risk],
        "Outbreak chance %": (view.probability * 100).round().astype(int),
        "Cases now": view.cases_now.round().astype("Int64"),
        "Expected cases": view.expected_cases.round().astype(int),
        "Alert level": view.alert_level.round().astype(int)}), hide_index=True, height=620,
        width="stretch")

elif page == PAGES[3]:
    tests, metrics = get_tests()
    st.write("These forecasts were made for 2025 and 2026 by a model trained **only on data before 2025**, "
             "so we can compare them fairly with what really happened.")
    district = st.selectbox("District", names, index=names.index("Trincomalee"), key="check")
    t = tests[tests.district == district].sort_values("target_week")
    fig = go.Figure()
    fig.add_scatter(x=t.target_week, y=t.cases_target, name="What really happened", mode="lines",
                    line=dict(color=BLUE, width=2), hovertemplate="%{y:.0f}")
    fig.add_scatter(x=t.target_week, y=t.expected_cases, name="Forecast made 2 weeks before", mode="lines",
                    line=dict(color=ORANGE, width=2), hovertemplate="%{y:.0f}")
    fig.add_scatter(x=t.target_week, y=t.alert_level, name="Alert level", mode="lines",
                    line=dict(color=GREY, width=1, dash="dash"), hovertemplate="%{y:.0f}")
    st.plotly_chart(style(fig, y_title="Cases per week"), width="stretch")
    said, real = t["stack"] >= metrics["cut"], t.outbreak == 1
    a, b, c, e = st.columns(4)
    a.metric("Outbreak weeks warned", f"{int((said & real).sum())} of {int(real.sum())}")
    b.metric("Outbreak weeks missed", int((~said & real).sum()))
    c.metric("False alarms", int((said & ~real).sum()))
    e.metric("Average error", f"{(t.expected_cases - t.cases_target).abs().mean():.0f} cases")
    with st.expander("See every week as a table"):
        st.dataframe(pd.DataFrame({
            "Week starting": t.target_week.dt.date, "Forecast": t.expected_cases.round().astype(int),
            "Real cases": t.cases_target.astype(int), "Alert level": t.alert_level.round().astype(int),
            "Risk given": [risk_level(x, metrics["cut"]) for x in t["stack"]],
            "Outbreak?": real.map({True: "Yes", False: "No"})}), hide_index=True, width="stretch")

elif page == PAGES[4]:
    _, metrics = get_tests()
    st.markdown(
        "**Model:** a stacked ensemble. LightGBM and CatBoost each estimate the chance of an outbreak, a second "
        "LightGBM predicts case numbers, and a small final model combines them.\n\n"
        "**Outbreak** means more cases than the district's alert level: the 75th percentile of the same time of "
        "year in the last 5 years, and at least 10 cases.")
    st.markdown("**Test on 2025 and 2026, which the model had never seen**")
    st.dataframe(pd.DataFrame(metrics["test"]).T[["roc_auc", "pr_auc", "f1", "precision", "recall"]].round(3)
                 .rename(columns={"roc_auc": "ROC-AUC", "pr_auc": "PR-AUC", "f1": "F1",
                                  "precision": "Precision", "recall": "Recall"}), width="stretch")
    st.markdown(
        "**Limits**\n- Only reported cases are counted, and reports can arrive late.\n"
        "- Data from July 2021 to December 2022 was damaged in the source and is left out.\n"
        "- Weather comes from satellites in large grid squares, so nearby districts can share the same values.\n"
        "- This is a student project. It does not replace advice from the Ministry of Health or a doctor.\n\n"
        "**Data:** Weekly Epidemiological Reports (Epidemiology Unit, Ministry of Health) through denguedatahub; "
        "National Dengue Control Unit through nuuuwan/lk_dengue; NASA POWER weather.")
