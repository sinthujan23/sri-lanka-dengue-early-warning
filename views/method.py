"""How does it work, how good is it, and what are its limits?"""
import streamlit as st

import ui

_, metrics = ui.get_tests()
st.title("How the forecast works", anchor=False)
ui.lead("The model compares each district with its own past, not with other districts.")
with st.container(border=True, key="card_steps"):
    ui.html("<div class='steps'><div><b>1. Look back</b><p>It reads 32 facts: recent cases here and across the country, the time of year, and rain, "
            "temperature and humidity over 12 weeks.</p></div><div><b>2. Ask three models</b><p>LightGBM and CatBoost each estimate the chance of an outbreak. "
            "A second LightGBM estimates the number of cases.</p></div><div><b>3. Combine them</b><p>A small logistic regression learned how much to trust each one. "
            "This method is called stacking.</p></div></div>")
    ui.note("An outbreak is a week with more cases than the alert level: the 75th percentile of the same time of year in the last five years, and never below 10 cases.")

with st.container(border=True, key="card_scores"):
    st.header("Results on 2025 and 2026", anchor=False)
    names = {"f1": "F1", "precision": "Precision", "recall": "Recall", "pr_auc": "PR-AUC", "roc_auc": "ROC-AUC"}
    head = "".join(f"<th scope='col'>{n}</th>" for n in names.values())
    body = "".join(f"<tr><th scope='row'>{model}</th>" + "".join(f"<td>{m[k]:.3f}</td>" for k in names) + "</tr>" for model, m in metrics["test"].items())
    ui.html(f"<div class='scores'><table><thead><tr><th scope='col'>Model</th>{head}</tr></thead><tbody>{body}</tbody></table></div>")
    ui.note("Higher is better, and 1 is perfect. Precision is the share of warnings that were right. Recall is the share of outbreaks that had a warning. F1 balances the two.")
    c = metrics["cases"]
    ui.note(f"Average error in case numbers: {c['Model']['mae']:.1f} a week, against {c['Same as now (baseline)']['mae']:.1f} when assuming nothing changes. "
            "The lead over logistic regression is small.")

left, right = st.columns(2, gap="small")
with left.container(border=True, key="card_limits", height="stretch"):
    st.header("Limits", anchor=False)
    st.markdown("- It is better at saying whether an outbreak will continue than at finding a new one.\n"
                "- Only reported cases are counted, and some reports arrive late.\n"
                "- Data from July 2021 to December 2022 was damaged in the source, so it is left out.\n"
                "- Nearby districts can share the same weather values.")
with right.container(border=True, key="card_sources", height="stretch"):
    st.header("Sources", anchor=False)
    st.markdown("- [National Dengue Control Unit](https://www.dengue.health.gov.lk/weekly-report/), weekly updates\n"
                "- Epidemiology Unit reports, through [denguedatahub](https://github.com/thiyangt/denguedatahub)\n"
                "- [NASA POWER](https://power.larc.nasa.gov/), weather\n"
                "- [geoBoundaries](https://www.geoboundaries.org/), district map\n"
                "- [World Health Organization](https://www.who.int/news-room/fact-sheets/detail/dengue-and-severe-dengue), health advice")
