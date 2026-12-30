# Dengue early warning for Sri Lanka

This app predicts whether each of Sri Lanka's 26 health districts will have a **dengue outbreak two weeks
ahead**. It shows a low, medium or high risk, the expected number of cases, what to do, and the reasons.

Built for CM4371 Machine Learning & Pattern Recognition.

![The app showing the forecast for Trincomalee](docs/images/app_my_district.png)

## Why it matters

Dengue control works best before cases peak, because clearing mosquito breeding places takes time. In 2026
the National Dengue Control Unit reported 122,711 suspected cases up to 20 December, compared with 49,360 in
the same period of 2025. Two weeks of warning gives families and health teams time to act.

## Dataset

**[data/processed/dengue_weather_weekly.csv](data/processed/dengue_weather_weekly.csv)**:
27,118 weekly records for 26 districts, from December 2006 to 20 December 2026, with dengue cases and weather.
Sources, columns and known problems are in the **[data card](data/DATA_CARD.md)**.

> **Data warning.** In the public source file, numbers above 99 lost digits from July 2021 to December 2022.
> It shows 31,674 cases for 2022, but the official total is 76,689. These weeks are marked and not used.

## Run it on your computer

You need Python 3.13.

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501. The trained model is included, so no training is needed. The first page
takes about 15 seconds to load. After installation, the app needs no internet connection.

| Page | What it answers |
|---|---|
| My district | Is my district at risk, and what should I do? |
| Island map | Which districts are at risk? |
| Try your numbers | What happens if I enter new case and rain numbers? |
| Track record | Were earlier forecasts right? |
| How it works | How was the model built and tested, and what are its limits? |

![Map and table of all districts](docs/images/app_all_districts.png)

![Entering new numbers changes the forecast](docs/images/app_your_numbers.png)

To repeat every step:

```bash
python src/download_data.py      # 1. download the raw data
python src/prepare_data.py       # 2. clean it and join the weather
python src/tune.py lgbm_clf      # 3. choose settings (also run with lgbm_reg and cat_clf)
python src/train.py              # 4. train, compare with the baselines, save the model
python -m pytest tests -q        # 5. run the checks
```

## Model

An **outbreak** is a week with more cases than the district's alert level: the 75th percentile of the same time
of year in the previous 5 years, and never below 10 cases.

The model is a **stacked ensemble**:

1. LightGBM estimates the chance of an outbreak.
2. CatBoost estimates the same chance in a different way.
3. A second LightGBM predicts how much case numbers will change.
4. A small logistic regression learns how much to trust each one.

It uses 32 inputs: recent cases and trends, the national and provincial situation, the season, the usual level,
and rain, temperature and humidity over the past 12 weeks. Every input uses only past information.

## Results

Tested on 2025 and 2026 (2,573 forecasts). The model was trained only on data before 2025.

| Model | F1 | Precision | Recall | PR-AUC | ROC-AUC |
|---|---|---|---|---|---|
| Same as now (baseline) | 0.768 | 0.784 | 0.753 | 0.687 | 0.809 |
| Decision tree (baseline) | 0.753 | 0.792 | 0.718 | 0.824 | 0.884 |
| Logistic regression (baseline) | 0.790 | 0.751 | 0.833 | 0.841 | 0.905 |
| LightGBM | 0.791 | 0.791 | 0.791 | 0.871 | 0.913 |
| CatBoost | 0.790 | 0.762 | 0.821 | 0.868 | 0.912 |
| **Stacked ensemble (final)** | **0.798** | 0.773 | 0.824 | 0.864 | 0.913 |

For case numbers, the average error is 20.7 cases a week, compared with 24.2 for "same as now".

The stack was chosen because it was best on the validation years. Its lead over logistic regression is small.
On the test, LightGBM alone ranks outbreaks slightly better (PR-AUC), while the stack has the best F1.

## Limits

- New outbreaks are hard to see coming. Of 251 outbreak weeks that began from below the alert level, the model
  warned about 94 (37%). It is better at saying whether a current outbreak will continue.
- Only reported cases are counted, and some reports arrive late.
- Weather comes from satellites in squares about 50 km wide, so nearby districts can share values.
- This is a student project. It does not replace advice from the Ministry of Health or a doctor.

## Files

| Path | Contents |
|---|---|
| `app.py`, `views/` | The Streamlit app and its five pages |
| `ui.py`, `static/` | Shared design, page elements, font and logo |
| `src/` | Download, cleaning, features, tuning, training and forecasting |
| `data/` | Raw data, final dataset, district map and data card |
| `models/` | Trained model, chosen settings, test results |
| `tests/` | Checks, including one that no input uses future data |

## Credits and licence

Dengue cases: Epidemiology Unit, Ministry of Health, through
[denguedatahub](https://github.com/thiyangt/denguedatahub) (T. S. Talagala, GPL-3); National Dengue Control Unit
[weekly updates](https://www.dengue.health.gov.lk/weekly-report/), partly through
[nuuuwan/lk_dengue](https://github.com/nuuuwan/lk_dengue) (MIT). Weather: [NASA POWER](https://power.larc.nasa.gov/).
District map: [geoBoundaries](https://www.geoboundaries.org/), from OpenStreetMap contributors (ODbL 1.0).
Font: [Public Sans](https://public-sans.digital.gov/) (SIL Open Font License).
Libraries: LightGBM, CatBoost, scikit-learn, Optuna, pandas, Streamlit, Plotly.

The code and dataset are shared under [GPL-3](LICENSE), the licence of the main data source.
