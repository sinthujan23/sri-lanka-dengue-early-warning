"""Step 2: clean the raw data and build data/processed/dengue_weather_weekly.csv.

One row = one district in one week. `cases_reported` is the number in the source file. `cases` is the
number after checking; it is empty when the source is known to be wrong. `quality` says why.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from districts import DISTRICTS, RENAME

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"

# In these weeks numbers above 99 lost digits when the PDF reports were read (Colombo falls from 216
# to 13 in one week, and no district is ever above 100). The 2022 total is 31,674 in the file, but
# the official total is 76,689. The true values cannot be recovered, so they are treated as missing.
DIGIT_LOSS = ("2021-07-17", "2022-12-24")
# The newest weeks in the main file are incomplete, so NDCU reports are used from this week.
NDCU_FROM = "2026-08-17"


def load_main():
    d = pd.read_csv(RAW / "wer_weekly_cases.csv")
    d["week_start"] = pd.to_datetime(d["start.date"], format="mixed")  # two date formats in the file
    d["week_end"] = pd.to_datetime(d["end.date"], format="mixed")
    d["district"] = d["district"].replace(RENAME)
    d = d.rename(columns={"cases": "cases_reported"})
    d["source"] = "WER"
    return d[["week_start", "week_end", "district", "cases_reported", "source"]]


def load_ndcu():
    """Weekly cases from the NDCU updates. Weeks with no report are found from the running totals."""
    n = pd.read_csv(RAW / "ndcu_weekly_2026.csv", parse_dates=["week_end"])
    wide = lambda col: n.pivot(index="week_end", columns="district_name", values=col).sort_index()
    this_week, last_week, total = (wide(c) for c in (
        "n_this_year_this_week", "n_this_year_last_week", "cum_n_this_year"))
    last_week.index = last_week.index - pd.Timedelta(days=7)
    cases = this_week.combine_first(last_week)
    for a, b in zip(total.index[:-1], total.index[1:]):
        between = pd.date_range(a + pd.Timedelta(days=7), b, freq="7D")
        gaps = [w for w in between if w not in cases.index]
        if len(gaps) == 1:
            known = cases.loc[[w for w in between if w in cases.index]].sum()
            cases.loc[gaps[0]] = (total.loc[b] - total.loc[a] - known).clip(lower=0)
    t = cases.sort_index().rename_axis("week_end").reset_index().melt(
        "week_end", var_name="district", value_name="cases_reported")
    t["week_start"] = t.week_end - pd.Timedelta(days=6)
    t["source"] = "NDCU"
    return t


def clean(d, ndcu):
    d = d.sort_values(["district", "week_start"]).reset_index(drop=True)

    # A week that repeats the previous week in (nearly) every district is a copy, not a real report
    same = d.groupby("district").cases_reported.diff().eq(0).groupby(d.week_start).mean()
    copied = set(same[same >= 0.9].index)
    d["quality"] = np.where(d.week_start.isin(copied), "copied_week", "ok")
    d.loc[d.week_start.between(*DIGIT_LOSS), "quality"] = "digit_loss"

    # Replace copied 2026 weeks (and the one before, as either may be the wrong one) and late weeks
    bad_2026 = {w for w in copied if w.year == 2026}
    use = bad_2026 | {w - pd.Timedelta(days=7) for w in bad_2026}
    ndcu = ndcu[ndcu.week_start.isin(use) | (ndcu.week_start >= NDCU_FROM)].assign(quality="ok")
    keys = pd.MultiIndex.from_frame(ndcu[["week_start", "district"]])
    d = d[~pd.MultiIndex.from_frame(d[["week_start", "district"]]).isin(keys)]
    d = pd.concat([d, ndcu]).sort_values(["district", "week_start"]).reset_index(drop=True)

    # Add rows that are absent from the source, so that every week has all 26 districts
    weeks = d.drop_duplicates("week_start")[["week_start", "week_end"]]
    d = weeks.merge(pd.DataFrame({"district": list(DISTRICTS)}), how="cross").merge(
        d, on=["week_start", "week_end", "district"], how="left")
    d["quality"] = d.quality.fillna("no_report")
    d["source"] = d.source.fillna("none")
    d = d.sort_values(["district", "week_start"]).reset_index(drop=True)

    # Zero cases in a district that normally has 10 or more a week means "no report received"
    usual = d.cases_reported.where(d.quality == "ok").groupby(d.district).transform(
        lambda s: s.shift(1).rolling(8, min_periods=4).median())
    d.loc[(d.cases_reported == 0) & (usual >= 10) & (d.quality == "ok"), "quality"] = "no_report"

    d["cases"] = d.cases_reported.where(d.quality == "ok")
    return d


def weekly_weather(weeks):
    w = pd.read_csv(RAW / "nasa_power_daily.csv.gz", parse_dates=["date"])
    starts = np.sort(weeks.week_start.unique())
    w = w[w.date >= starts[0]]
    w["week_start"] = starts[np.searchsorted(starts, w.date.values, side="right") - 1]
    w["rainy"] = w.PRECTOTCORR >= 1
    return w.groupby(["district", "week_start"]).agg(
        rain_mm=("PRECTOTCORR", "sum"), rainy_days=("rainy", "sum"), temp_mean_c=("T2M", "mean"),
        temp_max_c=("T2M_MAX", "mean"), temp_min_c=("T2M_MIN", "mean"), humidity_pct=("RH2M", "mean"),
    ).round(2).reset_index()


def main():
    d = clean(load_main(), load_ndcu())
    d = d.merge(weekly_weather(d), on=["district", "week_start"], how="left", validate="1:1")
    for i, col in enumerate(("latitude", "longitude", "province")):
        d[col] = d.district.map(lambda name: DISTRICTS[name][i])
    d["year"] = d.week_start.dt.year
    cols = ["week_start", "week_end", "year", "district", "province", "latitude", "longitude",
            "cases", "cases_reported", "quality", "source", "rain_mm", "rainy_days", "temp_mean_c",
            "temp_max_c", "temp_min_c", "humidity_pct"]
    d = d[cols].sort_values(["week_start", "district"])
    d[["cases", "cases_reported"]] = d[["cases", "cases_reported"]].astype("Int64")

    assert not d.duplicated(["week_start", "district"]).any()
    assert d.groupby("week_start").district.nunique().eq(26).all()
    assert d.rain_mm.notna().all() and d.cases.dropna().ge(0).all()
    OUT.mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT / "dengue_weather_weekly.csv", index=False)
    print(f"{len(d):,} rows, {d.week_start.nunique():,} weeks, "
          f"{d.week_start.min().date()} to {d.week_end.max().date()}")
    print(d.groupby(["quality", "source"]).size().to_string())


if __name__ == "__main__":
    main()
