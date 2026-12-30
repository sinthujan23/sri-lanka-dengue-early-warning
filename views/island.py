"""Which districts are at risk?"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui

table, _ = ui.get_forecast()
count = table.risk.value_counts()
st.title(f"{count.get('High', 0)} of 26 districts are at high risk", anchor=False)
ui.lead(f"Forecast for {ui.week_text(table.target_week.iloc[0])}.")

left, right = st.columns([1, 1.15], gap="small")
with left.container(border=True, key="card_map"):
    ui.html("<div class='legend'>" + "".join(
        f"<span><i style='background:{ui.RISK[k]['map']}'></i>{k} risk: {count.get(k, 0)}</span>" for k in ui.RISK) + "</div>")
    fig = go.Figure()
    for r in table[table.district != "Kalmunai"].itertuples():
        x, y = ui.get_shapes()[r.district]
        fig.add_scatter(x=x, y=y, mode="lines", fill="toself", fillcolor=ui.RISK[r.risk]["map"], line=dict(color="white", width=1.2),
                        hoveron="fills", text=ui.hover_text(r), hoverinfo="text")
    k = next(table[table.district == "Kalmunai"].itertuples())          # a health area inside Ampara district, shown as a point
    fig.add_scatter(x=[ui.DISTRICTS["Kalmunai"][1]], y=[ui.DISTRICTS["Kalmunai"][0]], mode="markers+text", text=["Kalmunai"],
                    textposition="middle right", textfont=dict(size=12, color=ui.INK), hovertext=ui.hover_text(k), hoverinfo="text",
                    marker=dict(size=13, color=ui.RISK[k.risk]["map"], line=dict(color="white", width=2)))
    fig.update_xaxes(visible=False, range=[79.55, 82.4], fixedrange=True, constrain="domain")
    fig.update_yaxes(visible=False, range=[5.88, 9.88], fixedrange=True, scaleanchor="x", scaleratio=1.01, constrain="domain")
    fig.update_layout(height=576, showlegend=False, plot_bgcolor="white", hovermode="closest", margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="white", dragmode=False,
                      font=dict(family="Public Sans, sans-serif"), hoverlabel=dict(bgcolor="white", bordercolor=ui.LINE, font_color=ui.INK))
    ui.show(fig, "map")
with right.container(border=True, key="card_table", height="stretch"):
    v = table.sort_values("probability", ascending=False)
    st.dataframe(
        pd.DataFrame({"District": v.district.astype(str), "Risk": [f"{ui.RISK[r]['sign']} {r}" for r in v.risk],
                      "Outbreak chance": v.probability * 100, "Latest": v.cases_now.round().astype(int),
                      "Expected": v.expected_cases.round().astype(int)}),
        hide_index=True, height=614, width="stretch",
        column_config={"Outbreak chance": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100),
                       "Latest": st.column_config.NumberColumn(help="Cases in the latest week"),
                       "Expected": st.column_config.NumberColumn(help="Expected cases in the forecast week")})
ui.note("Kalmunai is a separate health area inside Ampara district, so it is shown as a circle. Map: geoBoundaries, OpenStreetMap contributors.")
