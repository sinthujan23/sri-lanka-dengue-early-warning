"""Step 1: download the raw data into data/raw.

Sources
- Weekly dengue cases (2006-2026): Weekly Epidemiological Reports, Epidemiology Unit, Ministry of
  Health, via the denguedatahub project (T. S. Talagala, GPL-3).
- Weekly dengue updates (2026): National Dengue Control Unit, via nuuuwan/lk_dengue (MIT).
- Daily weather: NASA POWER project (free to use, credit required).
"""
import io
import json
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from districts import DISTRICTS

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
# Fixed versions, so everyone who runs this gets the same data
HUB = "https://raw.githubusercontent.com/thiyangt/denguedatahub/6fd04ff513a5586b2338d02af759e06e3aa771d2"
NDCU = "https://raw.githubusercontent.com/nuuuwan/lk_dengue/7d014973e2c551f43679f73ee2eddb31d9eee027"
NDCU_TREE = "https://api.github.com/repos/nuuuwan/lk_dengue/git/trees/7d014973e2c551f43679f73ee2eddb31d9eee027?recursive=1"
WEATHER_START, WEATHER_END = "20061001", "20261025"


def fetch(url, tries=3):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read().decode("utf-8")
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(3 * (attempt + 1))


def weekly_cases():
    (RAW / "wer_weekly_cases.csv").write_text(
        fetch(f"{HUB}/data-raw/srilanka_weekly_data.csv"), encoding="utf-8", newline="")


def ndcu_updates():
    tree = json.loads(fetch(NDCU_TREE))["tree"]
    paths = sorted(x["path"] for x in tree if re.fullmatch(
        r"data/NDCUWeekly/2026/[\d-]+/[\d-]+/custom_data/cases_by_district\.tsv", x["path"]))
    parts = []
    for path in paths:
        t = pd.read_csv(io.StringIO(fetch(f"{NDCU}/{path}")), sep="\t")
        t.insert(0, "week_end", path.split("/")[4])
        parts.append(t)
    pd.concat(parts).to_csv(RAW / "ndcu_weekly_2026.csv", index=False)


def weather_one(name):
    lat, lon, _ = DISTRICTS[name]
    text = fetch(
        "https://power.larc.nasa.gov/api/temporal/daily/point?community=AG&format=CSV"
        "&parameters=PRECTOTCORR,T2M,T2M_MAX,T2M_MIN,RH2M"
        f"&latitude={lat}&longitude={lon}&start={WEATHER_START}&end={WEATHER_END}")
    t = pd.read_csv(io.StringIO(text.split("-END HEADER-")[1].lstrip()))
    t.insert(0, "date", pd.to_datetime(t.YEAR * 1000 + t.DOY, format="%Y%j"))
    t.insert(0, "district", name)
    return t.drop(columns=["YEAR", "DOY"])


def weather():
    with ThreadPoolExecutor(4) as pool:  # keep it polite: 4 requests at a time
        parts = list(pool.map(weather_one, DISTRICTS))
    pd.concat(parts).to_csv(RAW / "nasa_power_daily.csv.gz", index=False)


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        for job in [pool.submit(f) for f in (weekly_cases, ndcu_updates, weather)]:
            job.result()
    for f in sorted(RAW.iterdir()):
        print(f"{f.name}: {f.stat().st_size / 1e6:.2f} MB")
