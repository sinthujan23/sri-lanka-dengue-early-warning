"""Use the trained model: newest forecast, 'what if' forecast, and the reasons behind a forecast."""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from features import build, load
from train import level2_inputs, predict_level1

MODEL_FILE = Path(__file__).resolve().parents[1] / "models" / "dengue_model.joblib"

# Model inputs grouped into words that anyone can understand
REASONS = {
    "Recent cases in this district": ["log_cases", "now_vs_alert"],
    "Rising or falling trend here": ["growth_"],
    "Cases in the rest of the country": ["country_", "province_"],
    "Time of year and usual level": ["season_", "log_normal", "log_alert"],
    "Rain, temperature and humidity": ["rain_", "rainy_", "temp_", "humidity_"],
    "The district itself": ["district"],
}


def load_model():
    return joblib.load(MODEL_FILE)


def risk_level(p, cut):
    """High = the model expects an outbreak. Medium = at least half way to that point."""
    return "High" if p >= cut else "Medium" if p >= cut / 2 else "Low"


def forecast(model, d, district=None):
    """Forecast from the newest week in `d` for every district (or one)."""
    recent = d[d.week_start >= d.week_start.max() - pd.Timedelta(days=int(6.5 * 366))]
    table, _ = build(recent)
    rows = table[table.week_start == table.week_start.max()]
    if district:
        rows = rows[rows.district == district]
    p = predict_level1(model["level1"], rows, model["inputs"])
    out = rows[["week_start", "target_week", "district", "cases_now", "normal_level", "alert_level"]].copy()
    out["expected_cases"] = p.expected_cases
    out["probability"] = model["level2"].predict_proba(level2_inputs(p))[:, 1]
    out["risk"] = [risk_level(x, model["cut"]) for x in out.probability]
    return out.reset_index(drop=True), rows.reset_index(drop=True)


def what_if(model, d, district, cases, rain):
    """Forecast again after replacing the last weeks of cases and rain for one district."""
    d = d.sort_values(["district", "week_start"]).copy()
    d["cases"] = d.cases.astype(float)
    last = d.index[d.district == district]
    d.loc[last[-len(cases):], "cases"] = np.asarray(cases, float)
    d.loc[last[-len(rain):], "rain_mm"] = np.asarray(rain, float)
    return forecast(model, d, district)


def reasons(model, row):
    """How much each group of inputs pushed the outbreak risk up (+) or down (-): SHAP values."""
    inputs = model["inputs"]
    shap = model["level1"]["lgbm"].predict_proba(row[inputs], pred_contrib=True)[0][:-1]
    total = {name: 0.0 for name in REASONS}
    for col, value in zip(inputs, shap):
        group = next(g for g, starts in REASONS.items() if any(col.startswith(s) for s in starts))
        total[group] += float(value)
    return pd.Series(total).sort_values(key=abs, ascending=False)


if __name__ == "__main__":
    table, _ = forecast(load_model(), load())
    print(table.sort_values("probability", ascending=False).round(2).to_string(index=False))
