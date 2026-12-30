"""Step 4: choose hyperparameters with Optuna. Usage: python src/tune.py lgbm_clf|cat_clf|lgbm_reg

Each setting is scored on five validation years. For each year the model is trained only on earlier
data. 2021 and 2022 are not used because their numbers are damaged, and 2025-2026 is never touched.
"""
import json
import sys
from pathlib import Path

import numpy as np
import optuna
from joblib import Parallel, delayed
from sklearn.metrics import average_precision_score

from features import build, load
from models import SEED, catboost_classifier, lgbm_classifier, lgbm_regressor

MODELS = Path(__file__).resolve().parents[1] / "models"
YEARS = [2018, 2019, 2020, 2023, 2024]
JOBS = {"lgbm_clf": (40, 3), "lgbm_reg": (30, 2), "cat_clf": (16, 5)}   # trials, processes


def lgbm_space(t):
    return dict(
        n_estimators=t.suggest_int("n_estimators", 100, 500, step=50),
        learning_rate=t.suggest_float("learning_rate", 0.01, 0.08, log=True),
        num_leaves=t.suggest_int("num_leaves", 4, 31),
        min_child_samples=t.suggest_int("min_child_samples", 40, 400, log=True),
        subsample=t.suggest_float("subsample", 0.5, 1.0),
        colsample_bytree=t.suggest_float("colsample_bytree", 0.2, 0.8),
        reg_lambda=t.suggest_float("reg_lambda", 0.1, 50, log=True))


def cat_space(t):
    return dict(
        iterations=t.suggest_int("iterations", 100, 350, step=50),
        learning_rate=t.suggest_float("learning_rate", 0.02, 0.12, log=True),
        depth=t.suggest_int("depth", 3, 6),
        l2_leaf_reg=t.suggest_float("l2_leaf_reg", 1, 50, log=True),
        rsm=t.suggest_float("rsm", 0.2, 0.8))


def one_year(kind, params, train, test, inputs):
    if kind == "lgbm_reg":
        p = lgbm_regressor(params, 1).fit(train[inputs], train.target).predict(test[inputs])
        return -float(np.sqrt(np.mean((p - test.target) ** 2)))
    make = lgbm_classifier if kind == "lgbm_clf" else catboost_classifier
    p = make(params, 1).fit(train[inputs], train.outbreak).predict_proba(test[inputs])[:, 1]
    return average_precision_score(test.outbreak, p)


def main(kind):
    table, inputs = build(load())
    table = table.dropna(subset=["target", "outbreak"])
    splits = [(table[table.target_week < f"{y}-01-01"],
               table[(table.week_start >= f"{y}-01-01") & (table.target_week < f"{y + 1}-01-01")])
              for y in YEARS]
    trials, processes = JOBS[kind]
    with Parallel(n_jobs=processes) as pool:
        def objective(t):
            params = cat_space(t) if kind == "cat_clf" else lgbm_space(t)
            return float(np.mean(pool(delayed(one_year)(kind, params, a, b, inputs) for a, b in splits)))
        optuna.logging.set_verbosity(optuna.logging.WARNING)
        study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=SEED))
        study.optimize(objective, n_trials=trials)
    MODELS.mkdir(exist_ok=True)
    result = {"score": study.best_value, "first_trial": study.trials[0].value, "trials": trials,
              "metric": "-RMSE (log change)" if kind == "lgbm_reg" else "PR-AUC",
              "params": study.best_params}
    (MODELS / f"params_{kind}.json").write_text(json.dumps(result, indent=2))
    print(kind, json.dumps(result))


if __name__ == "__main__":
    main(sys.argv[1])
