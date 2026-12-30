"""Dengue early warning for Sri Lanka. Run with: streamlit run app.py"""
import streamlit as st

import ui

st.set_page_config(page_title="Dengue Early Warning, Sri Lanka", page_icon=str(ui.ROOT / "static" / "logo_mark.svg"), layout="wide")
st.logo(str(ui.ROOT / "static" / "logo.svg"), size="large")
ui.html(ui.CSS)

pages = [
    st.Page("views/district.py", title="My district", default=True),
    st.Page("views/island.py", title="Island map"),
    st.Page("views/simulate.py", title="Try your numbers"),
    st.Page("views/record.py", title="Track record"),
    st.Page("views/method.py", title="How it works"),
]
page = st.navigation(pages, position="top")
ui.phone_menu(pages, page)
page.run()
ui.footer()
