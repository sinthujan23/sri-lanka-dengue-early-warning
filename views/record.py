"""How good were earlier forecasts?"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from forecast import risk_level

tests, metrics = ui.get_tests()
head, chooser = st.columns([2.2, 1], vertical_alignment="bottom")
with head:
    st.title("Were earlier forecasts right?", anchor=False)
    ui.lead("These forecasts for 2025 and 2026 come from a model that learned only from data before 2025, so this is a fair test.")
with chooser:
    district = ui.pick_district("record")

t = tests[tests.district == district].sort_values("target_week")
said, real = t["stack"] >= metrics["cut"], t.outbreak == 1
with st.container(border=True, key="card_record"):
    caught = f"{int((said & real).sum())} of {int(real.sum())}" if real.any() else "None"
    ui.html(f"<dl class='facts' style='border:0;padding:0;margin:0'><div><dt>outbreak weeks had a warning</dt><dd>{caught}</dd></div>"
            f"<div><dt>false alarms in {len(t)} weeks</dt><dd>{int((said & ~real).sum())}</dd></div>"
            f"<div><dt>cases a week, the average error</dt><dd>{(t.expected_cases - t.cases_target).abs().mean():.0f}</dd></div></dl>")
    fig = go.Figure([
        ui.real_line(t.target_week, t.cases_target),
        go.Scatter(x=t.target_week, y=t.expected_cases, name="Forecast, made two weeks earlier", mode="lines",
                   line=dict(color=ui.FORECAST, width=2), hovertemplate="%{y:.0f}"),
        ui.alert_line(t.target_week, t.alert_level)])
    ui.show(ui.style(fig, 380), "record")
    ui.note("Dengue cases per week. Above the dotted line counts as an outbreak.")
with st.expander("See every week in a table"):
    st.dataframe(pd.DataFrame({
        "Week starting": t.target_week.dt.date, "Forecast": t.expected_cases.round().astype(int), "Real cases": t.cases_target.astype(int),
        "Alert level": t.alert_level.round().astype(int), "Risk given": [f"{ui.RISK[r]['sign']} {r}" for r in (risk_level(x, metrics["cut"]) for x in t["stack"])],
        "Outbreak": real.map({True: "Yes", False: "No"})}), hide_index=True, width="stretch")
