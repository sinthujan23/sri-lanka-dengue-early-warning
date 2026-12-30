"""Draw the charts used in the README and report. Output: docs/images."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from features import build, load
from forecast import REASONS, load_model
from prepare_data import DIGIT_LOSS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images"
BLUE, ORANGE, INK, GREY, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.family": "Arial", "font.size": 10, "text.color": INK, "axes.labelcolor": GREY,
    "xtick.color": GREY, "ytick.color": GREY, "axes.edgecolor": GRID, "axes.spines.top": False,
    "axes.spines.right": False, "axes.axisbelow": True, "savefig.dpi": 200, "savefig.bbox": "tight"})


def cases_over_time(d):
    week = d.groupby("week_start").agg(cases=("cases", "sum"), good=("cases", "count"))
    line = week.cases.astype(float).where(week.good >= 13)
    top = 1.25 * line.max()
    fig, ax = plt.subplots(figsize=(7.2, 2.7))
    ax.axvspan(*pd.to_datetime(DIGIT_LOSS), color="#efefef", lw=0)
    ax.text(pd.Timestamp("2022-04-01"), 0.97 * top, "Damaged\ndata, left out", ha="center", va="top", fontsize=8, color=GREY)
    ax.axvspan(pd.Timestamp("2025-01-01"), d.week_end.max(), color="#e9f2fc", lw=0)
    ax.text(pd.Timestamp("2025-12-25"), 0.97 * top, "Test\nperiod", ha="center", va="top", fontsize=8, color=GREY)
    ax.plot(line.index, line, color=BLUE, lw=1.2)
    ax.set(ylabel="Dengue cases per week", ylim=(0, top), xlim=(d.week_start.min(), d.week_end.max()))
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    ax.grid(axis="y", color=GRID, lw=0.7)
    fig.savefig(OUT / "cases_over_time.png")


def model_comparison(metrics):
    test = metrics["test"]
    names = list(test)[::-1]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.5), sharey=True)
    for ax, key, title in zip(axes, ("f1", "pr_auc"), ("F1 score", "PR-AUC")):
        values = [test[n][key] for n in names]
        ax.barh(names, values, height=0.6, color=[BLUE if "final" in n else "#b9c4d0" for n in names])
        for y, v in enumerate(values):
            ax.text(v + 0.01, y, f"{v:.3f}", va="center", fontsize=9, color=INK)
        ax.set_title(title, loc="left", fontsize=10, fontweight="bold")
        ax.set(xlim=(0, 1), xticks=[])
        ax.spines[["bottom", "left"]].set_visible(False)
        ax.tick_params(length=0, labelcolor=INK)
    fig.tight_layout()
    fig.savefig(OUT / "model_comparison.png")


def what_matters(d):
    model = load_model()
    table, inputs = build(d)
    rows = table[(table.week_start >= "2025-01-01") & table.cases_now.notna()]
    shap = pd.DataFrame(model["level1"]["lgbm"].predict_proba(rows[inputs], pred_contrib=True)[:, :-1], columns=inputs)
    size = pd.Series({g: shap[[c for c in inputs if any(c.startswith(s) for s in starts)]].sum(axis=1).abs().mean()
                      for g, starts in REASONS.items()}).sort_values()
    share = 100 * size / size.sum()
    fig, ax = plt.subplots(figsize=(7.2, 2.3))
    ax.barh(share.index, share, height=0.6, color=BLUE)
    for y, v in enumerate(share):
        ax.text(v + 0.7, y, f"{v:.0f}%", va="center", fontsize=9)
    ax.set(xticks=[], xlim=(0, share.max() * 1.12))
    ax.spines[["bottom", "left"]].set_visible(False)
    ax.tick_params(length=0, labelcolor=INK)
    fig.savefig(OUT / "what_matters.png")
    return share


def check_trincomalee():
    t = pd.read_csv(ROOT / "models" / "test_predictions.csv", parse_dates=["target_week"])
    t = t[t.district == "Trincomalee"]
    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    ax.plot(t.target_week, t.alert_level, color=GREY, lw=1, ls="--", label="Alert level")
    ax.plot(t.target_week, t.cases_target, color=BLUE, lw=1.8, label="What really happened")
    ax.plot(t.target_week, t.expected_cases, color=ORANGE, lw=1.8, label="Forecast made 2 weeks before")
    ax.set(ylabel="Cases per week", ylim=(0, None), xlim=(t.target_week.min(), t.target_week.max()))
    ax.grid(axis="y", color=GRID, lw=0.7)
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.legend(frameon=False, ncol=3, loc="lower left", bbox_to_anchor=(0, 1), fontsize=9)
    fig.savefig(OUT / "trincomalee_check.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    data = load()
    cases_over_time(data)
    model_comparison(json.loads((ROOT / "models" / "metrics.json").read_text()))
    check_trincomalee()
    print(what_matters(data).round(1).to_string())
