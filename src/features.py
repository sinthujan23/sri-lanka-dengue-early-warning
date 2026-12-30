"""Step 3: turn the weekly table into model inputs.

Every input for week t uses only week t and earlier. The model predicts week t + 2.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "dengue_weather_weekly.csv"
HORIZON = 2          # weeks ahead
MIN_ALERT = 10       # an alert level is never below 10 cases a week
CATEGORICAL = ["district"]


def load():
    return pd.read_csv(DATA, parse_dates=["week_start", "week_end"])


def alert_levels(cases):
    """Normal and alert level for each district and week, from the previous 5 years only.

    For each week we collect the same time of year (3 weeks either side) in the previous 5 years.
    normal = median of those weeks, alert = 75th percentile (the "endemic channel" method).
    `cases` is a table with one row per week and one column per district.
    """
    values, dates = cases.to_numpy(float), cases.index
    normal, alert = np.full(values.shape, np.nan), np.full(values.shape, np.nan)
    for i, date in enumerate(dates):
        rows = []
        for back in range(1, 6):
            j = i - round(back * 52.18)
            rows += [k for k in range(j - 3, j + 4) if 0 <= k < len(dates) and k < i - 26]
        if len(rows) < 7:
            continue
        past = values[rows]
        enough = np.isfinite(past).sum(axis=0) >= 10
        if enough.any():
            normal[i, enough] = np.nanmedian(past[:, enough], axis=0)
            alert[i, enough] = np.nanpercentile(past[:, enough], 75, axis=0)
    make = lambda a: pd.DataFrame(a, index=dates, columns=cases.columns)
    return make(normal), make(np.maximum(alert, MIN_ALERT))


def build(d, horizon=HORIZON):
    """Return one row per district and week with inputs, target and helper columns."""
    d = d.sort_values(["week_start", "district"])
    table = lambda col: d.pivot(index="week_start", columns="district", values=col).astype(float)
    cases = table("cases")
    # Add empty future weeks so that the newest week also gets a row to predict from
    future = pd.date_range(cases.index[-1], periods=horizon + 1, freq="7D")[1:]
    normal, alert = alert_levels(cases.reindex(cases.index.append(future)))
    target_date = pd.Series(cases.index.append(future)[horizon:], index=cases.index)
    normal, alert = (x.shift(-horizon).loc[cases.index] for x in (normal, alert))

    known = cases.ffill(limit=2)                 # carry the last report for at most 2 weeks
    log = np.log1p(known)
    f = {"cases_now": known}
    for k in (1, 2, 3, 4, 6, 8):
        f[f"log_cases_lag{k}"] = log.shift(k)
    f["log_cases_now"] = log
    for k in (4, 8, 12, 52):
        f[f"log_cases_mean{k}"] = np.log1p(known.rolling(k, min_periods=max(2, k // 3)).mean())
    f["growth_1w"] = log - log.shift(1)
    f["growth_2w"] = log - log.shift(2)
    f["growth_4w"] = f["log_cases_mean4"] - f["log_cases_mean4"].shift(4)

    # What is happening in the rest of the country and in the same province
    country = np.log1p(known.mean(axis=1))
    for name, s in {"country_log_cases": country, "country_growth_2w": country - country.shift(2),
                    "country_growth_4w": country - country.shift(4)}.items():
        f[name] = pd.DataFrame({c: s for c in cases.columns})
    province = d.drop_duplicates("district").set_index("district").province
    f["province_growth_2w"] = f["growth_2w"].T.groupby(province).transform("mean").T

    # The usual level at the time of year being predicted
    f["log_normal"], f["log_alert"] = np.log1p(normal), np.log1p(alert)
    f["now_vs_alert"] = log - f["log_alert"]
    angle = 2 * np.pi * target_date.dt.dayofyear / 365.25
    f["season_sin"] = pd.DataFrame({c: np.sin(angle) for c in cases.columns})
    f["season_cos"] = pd.DataFrame({c: np.cos(angle) for c in cases.columns})

    # Rain makes breeding places; mosquitoes and the illness follow some weeks later
    rain, temp = table("rain_mm"), table("temp_mean_c")
    days, humid = table("rainy_days"), table("humidity_pct")
    for name, lag in (("0_3", 0), ("4_7", 4), ("8_11", 8)):
        f[f"rain_{name}w_ago"] = rain.shift(lag).rolling(4).sum()
        f[f"temp_{name}w_ago"] = temp.shift(lag).rolling(4).mean()
    f["rainy_days_0_3w_ago"] = days.rolling(4).sum()
    f["humidity_0_3w_ago"] = humid.rolling(4).mean()

    inputs = [c for c in f if c != "cases_now"]
    f["normal_level"], f["alert_level"] = normal, alert
    f["cases_target"] = cases.shift(-horizon)
    out = pd.concat({k: v.stack(future_stack=True) for k, v in f.items()}, axis=1)
    out.index.names = ["week_start", "district"]
    out = out.reset_index()
    out["target_week"] = out.week_start.map(target_date)
    out["target"] = np.log1p(out.cases_target) - out.log_cases_now   # change, on a log scale
    out["outbreak"] = (out.cases_target > out.alert_level).astype(float).where(
        out.cases_target.notna() & out.alert_level.notna())
    out["district"] = out.district.astype("category")
    return out, inputs + CATEGORICAL
