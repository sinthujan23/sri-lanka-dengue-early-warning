"""Is my district at risk, and what should I do?"""
import plotly.graph_objects as go
import streamlit as st

import ui

table, rows = ui.get_forecast()
data, cut = ui.get_data(), ui.get_model()["cut"]

head, chooser = st.columns([2.2, 1], vertical_alignment="bottom")
with head:
    st.title("Is dengue about to rise in your district?", anchor=False)
    ui.lead("Forecasts for all 26 health districts, two weeks ahead.")
with chooser:
    district = ui.pick_district("district")

i = table.index[table.district == district][0]
row = table.loc[i]
with st.container(border=True, key="answer"):
    left, right = st.columns([1.55, 1], gap="large")
    with left:
        ui.answer(row, cut)
    with right:
        ui.actions(row.risk)

left, right = st.columns([1.55, 1], gap="small")
with left.container(border=True, key="card_history", height="stretch"):
    st.header("The last 12 months", anchor=False)
    h = data[data.district == district].tail(52)
    a = ui.get_alert_history()
    a = a[(a.district == district) & (a.target_week >= h.week_start.min())]
    fig = go.Figure([ui.real_line(h.week_start, h.cases), ui.alert_line(a.target_week, a.alert_level)])
    fig.add_scatter(x=[h.week_start.iloc[-1], row.target_week], y=[row.cases_now, row.expected_cases], name="Forecast",
                    mode="lines+markers", line=dict(color=ui.FORECAST, width=2),
                    marker=dict(size=[0, 11], opacity=1, color=ui.FORECAST, line=dict(color="white", width=2)), hovertemplate="%{y:.0f}")
    ui.show(ui.style(fig), "history")
    ui.note("Dengue cases per week. Above the dotted line counts as an outbreak.")
with right.container(border=True, key="card_drivers", height="stretch"):
    ui.drivers(rows.loc[[i]])
