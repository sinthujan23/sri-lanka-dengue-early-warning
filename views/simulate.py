"""What happens to the forecast if the numbers change?"""
import pandas as pd
import streamlit as st

import ui
from forecast import what_if

data, model = ui.get_data(), ui.get_model()
table, rows = ui.get_forecast()
st.title("What if the numbers change?", anchor=False)
ui.lead("Enter newer case reports or rainfall for a district, and see how its forecast moves.")

left, right = st.columns([1, 1.25], gap="small")
with left.container(border=True, key="panel"):
    district = ui.pick_district("simulate")
    h = data[data.district == district].tail(4)
    with st.form(f"inputs_{district}", border=False):
        cases, rain = [], []
        a, b = st.columns(2)
        a.markdown("**Dengue cases**")
        b.markdown("**Rain (mm)**")
        for week, c, r in zip(h.week_start, h.cases, h.rain_mm):
            label = f"{week.day} {week:%b}"
            cases.append(a.number_input(f"Week of {label}", 0, 5000, int(c) if pd.notna(c) else 0, key=f"c_{district}_{label}"))
            rain.append(b.number_input(f"Rain, {label}", 0, 1000, int(round(r)), step=5, key=f"r_{district}_{label}"))
        pressed = st.form_submit_button("Update forecast", type="primary", width="stretch")
    if pressed:
        result, inputs = what_if(model, data, district, cases, rain)
        st.session_state["result"] = ((district, cases, rain), result.iloc[0], inputs.iloc[[0]])
    # Show a saved result only while the boxes still hold the numbers it was made from.
    numbers, saved, saved_inputs = st.session_state.get("result", (None, None, None))
    changed = numbers == (district, cases, rain)
    base = table[table.district == district].iloc[0]
    row, model_row = (saved, saved_inputs) if changed else (base, rows.loc[[base.name]])
    if changed:
        ui.html(f"<p class='lead' role='status'>With the real numbers, the chance is <b>{base.probability:.0%}</b> ({base.risk.lower()} risk). "
                f"With your numbers, it is <b>{row.probability:.0%}</b> ({row.risk.lower()} risk).</p>")
    else:
        ui.note("The boxes start with the latest real numbers. Change one to compare.")
with right.container(border=True, key="card_result"):
    ui.answer(row, model["cut"])
with right.container(border=True, key="card_drivers"):
    ui.drivers(model_row)
