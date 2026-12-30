"""Checks for the data, the features and the app. Run with: python -m pytest tests -q"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from features import HORIZON, build, load  # noqa: E402
from forecast import forecast, load_model, reasons, what_if  # noqa: E402


@pytest.fixture(scope="module")
def data():
    return load()


@pytest.fixture(scope="module")
def model():
    return load_model()


def test_dataset_is_complete(data):
    assert data.groupby("week_start").district.nunique().eq(26).all()
    assert not data.duplicated(["week_start", "district"]).any()
    assert data.cases.isna().equals(data.quality.ne("ok"))


@pytest.mark.parametrize("day", ["2019-07-06", "2025-06-07", "2026-07-06"])
def test_features_do_not_use_the_future(data, day):
    """Inputs for a week must be the same whether or not later weeks exist."""
    full, inputs = build(data)
    cut, _ = build(data[data.week_start <= day])
    numeric = [c for c in inputs if c != "district"] + ["alert_level"]
    a = full[full.week_start == day].set_index("district")[numeric]
    b = cut[cut.week_start == day].set_index("district")[numeric]
    assert len(a) == 26
    pd.testing.assert_frame_equal(a, b, check_exact=False, atol=1e-6)


def test_target_is_two_weeks_later(data):
    table, _ = build(data)
    row = table[(table.district == "Colombo") & (table.week_start == "2026-06-29")].iloc[0]
    later = data[(data.district == "Colombo") & (data.week_start == row.target_week)].iloc[0]
    assert HORIZON == 2 and (row.target_week - row.week_start).days == 14
    assert row.cases_target == later.cases


def test_forecast_is_sensible(data, model):
    table, rows = forecast(model, data)
    assert len(table) == 26 and table.probability.between(0, 1).all()
    assert np.isfinite(table.expected_cases).all() and (table.expected_cases >= 0).all()
    assert set(table.risk) <= {"Low", "Medium", "High"}
    assert len(reasons(model, rows.iloc[[0]])) == 6


def test_more_cases_give_more_risk(data, model):
    low, _ = what_if(model, data, "Trincomalee", [2, 2, 1, 1], [20, 20, 20, 20])
    high, _ = what_if(model, data, "Trincomalee", [20, 40, 70, 110], [20, 20, 20, 20])
    assert high.probability[0] > low.probability[0] + 0.3
    assert high.expected_cases[0] > low.expected_cases[0]


def test_app_pages_and_prediction():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception and len(app.metric) == 4
    for page in app.radio[0].options[2:]:
        app.radio[0].set_value(page).run()
        assert not app.exception, page
    app.radio[0].set_value("Enter your own numbers").run()
    app.number_input[3].set_value(150)
    app.button[0].click().run()
    assert not app.exception and len(app.metric) == 4
    assert app.radio[0].value == "Enter your own numbers"   # stays on the same page
