"""The models used in this project. They are defined once here and used by tune.py and train.py."""
import numpy as np
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

SEED = 42


def lgbm_classifier(params, threads=2):
    """Boosted trees: probability that the district is above its alert level in 2 weeks."""
    return LGBMClassifier(**params, subsample_freq=1, random_state=SEED, n_jobs=threads, verbose=-1)


def catboost_classifier(params, threads=2):
    """A second kind of boosted trees, which handles the district name in its own way."""
    return CatBoostClassifier(**params, cat_features=["district"], random_seed=SEED, verbose=0,
                              thread_count=threads, allow_writing_files=False)


def lgbm_regressor(params, threads=2):
    """Boosted trees: how much cases will change in 2 weeks (log scale)."""
    return LGBMRegressor(**params, subsample_freq=1, random_state=SEED, n_jobs=threads, verbose=-1)


def logistic_baseline():
    return make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))


def tree_baseline():
    return make_pipeline(SimpleImputer(), DecisionTreeClassifier(
        max_depth=5, min_samples_leaf=100, random_state=SEED))


def logit(p):
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))
