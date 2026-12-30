"""Step 5: train the stacked model, compare it with the baselines, and save everything the app needs.

Stacking in two levels:
  level 1  LightGBM classifier, CatBoost classifier, LightGBM regressor (case numbers)
  level 2  a small logistic regression that learns how much to trust each of them
Level 2 is trained only on predictions that level 1 made for years it had not seen.
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, f1_score, precision_score,
                             recall_score, roc_auc_score)

from features import build, load
from models import (catboost_classifier, lgbm_classifier, lgbm_regressor, logistic_baseline, logit,
                    tree_baseline)

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"
FOLD_YEARS = [2014, 2015, 2016, 2017, 2018, 2019, 2020, 2023, 2024]
TEST_START = "2025-01-01"


def params(kind):
    return json.loads((MODELS / f"params_{kind}.json").read_text())["params"]


def fit_level1(train, inputs, threads=2):
    return {
        "lgbm": lgbm_classifier(params("lgbm_clf"), threads).fit(train[inputs], train.outbreak),
        "cat": catboost_classifier(params("cat_clf"), threads).fit(train[inputs], train.outbreak),
        "reg": lgbm_regressor(params("lgbm_reg"), threads).fit(train[inputs], train.target)}


def predict_level1(level1, rows, inputs):
    change = level1["reg"].predict(rows[inputs])
    log_cases = change + rows.log_cases_now
    return pd.DataFrame({
        "lgbm": level1["lgbm"].predict_proba(rows[inputs])[:, 1],
        "cat": level1["cat"].predict_proba(rows[inputs])[:, 1],
        "expected_cases": np.maximum(np.expm1(log_cases), 0),
        "margin": log_cases - rows.log_alert}, index=rows.index)


def level2_inputs(p):
    return np.column_stack([logit(p.lgbm), logit(p.cat), p.margin])


def fit_level2(p, outbreak):
    return LogisticRegression(C=0.1).fit(level2_inputs(p), outbreak)


def split(table, start, end="2100-01-01"):
    """Train on targets before `start`; test on predictions made from `start` on (no overlap)."""
    return (table[table.target_week < start],
            table[(table.week_start >= start) & (table.target_week < end)])


def one_fold(table, inputs, year):
    train, test = split(table, f"{year}-01-01", f"{year + 1}-01-01")
    p = predict_level1(fit_level1(train, inputs, 2), test, inputs)
    numeric = [c for c in inputs if c != "district"]
    p["logistic"] = logistic_baseline().fit(train[numeric], train.outbreak).predict_proba(test[numeric])[:, 1]
    p["tree"] = tree_baseline().fit(train[numeric], train.outbreak).predict_proba(test[numeric])[:, 1]
    return p.assign(year=year)


def best_cut(outbreak, p):
    cuts = np.arange(0.2, 0.7, 0.01)
    return float(cuts[np.argmax([f1_score(outbreak, p >= c) for c in cuts])])


def scores(outbreak, p, cut):
    hit = np.asarray(p) >= cut
    return {"pr_auc": average_precision_score(outbreak, p), "roc_auc": roc_auc_score(outbreak, p),
            "f1": f1_score(outbreak, hit), "precision": precision_score(outbreak, hit),
            "recall": recall_score(outbreak, hit), "brier": brier_score_loss(outbreak, p), "cut": cut}


def main():
    table, inputs = build(load())
    numeric = [c for c in inputs if c != "district"]
    usable = table.dropna(subset=["target", "outbreak"])
    train, test = split(usable, TEST_START)
    print(f"train {len(train):,} rows, test {len(test):,} rows, {len(inputs)} inputs")

    folds = joblib.Parallel(n_jobs=5)(joblib.delayed(one_fold)(train, inputs, y) for y in FOLD_YEARS)
    oof = pd.concat(folds)
    truth = train.outbreak.loc[oof.index]
    level2 = fit_level2(oof, truth)
    # An honest validation score for the stack: level 2 for each year is trained on the other years
    oof["stack"] = np.nan
    for y in FOLD_YEARS:
        other, this = oof.year != y, oof.year == y
        oof.loc[this, "stack"] = fit_level2(oof[other], truth[other]).predict_proba(
            level2_inputs(oof[this]))[:, 1]

    level1 = fit_level1(train, inputs, 8)
    p = predict_level1(level1, test, inputs)
    p["stack"] = level2.predict_proba(level2_inputs(p))[:, 1]
    p["logistic"] = logistic_baseline().fit(train[numeric], train.outbreak).predict_proba(test[numeric])[:, 1]
    p["tree"] = tree_baseline().fit(train[numeric], train.outbreak).predict_proba(test[numeric])[:, 1]

    names = {"tree": "Decision tree (baseline)", "logistic": "Logistic regression (baseline)",
             "lgbm": "LightGBM", "cat": "CatBoost", "stack": "Stacked ensemble (final)"}
    validation = {n: scores(truth, oof[k], best_cut(truth, oof[k])) for k, n in names.items()}
    result = {}
    now = (test.cases_now > test.alert_level).astype(float)
    result["Same as now (baseline)"] = scores(test.outbreak, now, 0.5)
    for k, n in names.items():      # the cut-off always comes from validation, never from the test
        result[n] = scores(test.outbreak, p[k], validation[n]["cut"])
    errors = {"Same as now (baseline)": test.cases_now, "Model": p.expected_cases}
    cases = {n: {"mae": float(np.abs(v - test.cases_target).mean()),
                 "rmsle": float(np.sqrt(np.mean((np.log1p(v) - np.log1p(test.cases_target)) ** 2)))}
             for n, v in errors.items()}

    # Saved predictions for the test period come from the model that never saw that period
    keep = test[["week_start", "target_week", "district", "cases_now", "cases_target", "normal_level",
                 "alert_level", "outbreak"]].join(p)
    keep.round(4).to_csv(MODELS / "test_predictions.csv", index=False)
    oof.assign(outbreak=truth).round(4).to_csv(MODELS / "validation_predictions.csv", index=False)

    cut = validation[names["stack"]]["cut"]
    metrics = {"test": result, "validation": validation, "cases": cases, "cut": cut,
               "train_rows": len(train), "test_rows": len(test), "test_outbreak_share": float(test.outbreak.mean()),
               "level2_weights": dict(zip(["lgbm", "cat", "margin"], level2.coef_[0].round(3).tolist()))}
    (MODELS / "metrics.json").write_text(json.dumps(metrics, indent=2))

    # The app uses a model trained again on everything, including 2025-2026
    joblib.dump({"level1": fit_level1(usable, inputs, 8), "level2": level2, "inputs": inputs,
                 "cut": cut}, MODELS / "dengue_model.joblib", compress=3)

    show = lambda m: pd.DataFrame(m).T.round(3).to_string()
    print("\nVALIDATION\n" + show(validation), "\n\nTEST 2025-2026\n" + show(result),
          "\n\nCASE NUMBERS\n" + show(cases), "\n\nlevel 2 weights", metrics["level2_weights"])


if __name__ == "__main__":
    main()
