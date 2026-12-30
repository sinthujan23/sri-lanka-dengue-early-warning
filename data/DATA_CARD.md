# Data card: Sri Lanka weekly dengue and weather, 2006-2026

**File:** `data/processed/dengue_weather_weekly.csv`

| | |
|---|---|
| Records | 27,118 (one row = one district in one week) |
| Areas | 26 health districts: the 25 districts, with Kalmunai counted separately from Ampara |
| Period | 1,043 weeks, from 23 December 2006 to 20 December 2026 |
| Usable case counts | 25,001 (the rest are marked as faulty, see below) |

## Sources

| Data | Original source | Obtained through | Licence |
|---|---|---|---|
| Weekly cases, 2006-2026 | Weekly Epidemiological Reports, Epidemiology Unit, Ministry of Health, Sri Lanka | [denguedatahub](https://github.com/thiyangt/denguedatahub) by T. S. Talagala | GPL-3 |
| Weekly cases from 17 August 2026 | [Weekly Dengue Update](https://www.dengue.health.gov.lk/weekly-report/), National Dengue Control Unit | Official PDF reports, weeks 32 to 51 | Government report, credited |
| Weekly cases, 2 weeks in June 2026 | Weekly Dengue Update, National Dengue Control Unit | [nuuuwan/lk_dengue](https://github.com/nuuuwan/lk_dengue) | MIT |
| Daily weather | [NASA POWER](https://power.larc.nasa.gov/) | NASA POWER API | Free to use with credit |

This combined dataset is shared under **GPL-3**, because the main source uses that licence.

## Columns

| Column | Meaning |
|---|---|
| `week_start`, `week_end` | First and last day of the week (Saturday to Friday until 2025, Monday to Sunday from 2026) |
| `year` | Year of `week_start` |
| `district`, `province` | Health district and its province |
| `latitude`, `longitude` | Point used for the weather data (main town) |
| `cases` | Checked number of dengue cases. Empty if the source number is known to be wrong |
| `cases_reported` | Number exactly as given in the source |
| `quality` | `ok`, `digit_loss`, `copied_week` or `no_report` |
| `source` | `WER` (Weekly Epidemiological Report), `NDCU` (Control Unit) or `none` |
| `rain_mm` | Total rain in the week (mm) |
| `rainy_days` | Days with at least 1 mm of rain |
| `temp_mean_c`, `temp_max_c`, `temp_min_c` | Weekly mean of the daily mean, highest and lowest temperature (°C) |
| `humidity_pct` | Mean relative humidity (%) |

## Problems found and what was done

| Problem | Rows | Action |
|---|---|---|
| **Lost digits.** From the week of 17 July 2021 to the week of 24 December 2022, numbers above 99 lost digits when the PDF reports were read. Colombo drops from 216 to 13 in one week. The 2022 total is 31,674 in the source file, but the [official total is 76,689](https://reliefweb.int/report/sri-lanka/simplified-early-action-protocol-sri-lanka-dengue-seap-no-seap2024lk01). | 1,976 | `cases` left empty |
| **Copied weeks.** Weeks identical to the week before in every district (January 2012, February 2025). | 52 | `cases` left empty |
| **No report.** Zero cases in a district that usually has 10 or more a week, or a district absent from the source. | 89 | `cases` left empty |
| **Copied or late 2026 weeks.** Two identical weeks in June 2026, and incomplete numbers from 17 August 2026. | 520 | Replaced or added from Control Unit reports, which run to 20 December 2026 |
| Two date formats, and spelling differences in district names | | Made consistent |

All 20 Control Unit reports that were read match the national total printed in the same report.

## Map file

`geo/districts.geojson` holds simplified district borders for the app's map, from
[geoBoundaries](https://www.geoboundaries.org/) (OpenStreetMap contributors, ODbL 1.0). It is not used by the model.
Kalmunai is a health area inside Ampara district, so it has no border of its own there.

## Known limitations

- Only **reported** cases are counted. Real numbers are higher, and yearly totals here are often below
  the official ones (between 53% and 83% from 2007 to 2016), probably because of late reports.
- Two sources are joined in 2026. Their numbers are close but not identical for the same week.
- Weather comes from satellites and models, in grid squares about 50 km wide. Nearby districts such as
  Colombo and Gampaha share the same values.
- One point stands for a whole district, although weather differs inside large districts.
- Cases are per district, not per person, so large districts naturally have higher numbers.
