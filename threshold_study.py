"""Sweep feature groups, likelihoods and thresholds with chronological validation."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from bayes import CLI_FEATURE_SETS, load_raw_data, metrics, predict, training
from experiment import THRESHOLDS

OUT = Path("results/threshold_study")
DISTRIBUTIONS = ("gaussian", "uniform")
METRICS = ("accuracy", "precision", "recall", "f1")


def evaluate(train, labels, folds, name, features, distribution):
    predictions = {t: [] for t in THRESHOLDS}
    actual = []
    for past, inputs, answers in folds:
        model = training([train[i] for i in past], [labels[i] for i in past],
                         features, distribution)
        actual.extend(answers)
        for t in THRESHOLDS:
            predictions[t].extend(predict(row, model, t) for row in inputs)
    return [dict(distribution=distribution, features=name, threshold=t,
                 **metrics(predictions[t], actual)) for t in THRESHOLDS]


def run_split(train, labels, folds, split):
    rows = []
    for dist in DISTRIBUTIONS:
        for name, features in CLI_FEATURE_SETS.items():
            rows.extend(evaluate(train, labels, folds, name, features, dist))
    with (OUT / f"{split}.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return rows


def draw(metric, results):
    fig, axes = plt.subplots(2, 2, figsize=(15, 9), constrained_layout=True)
    for axes_row, (split, rows) in zip(axes, results.items()):
        for ax, dist in zip(axes_row, DISTRIBUTIONS):
            subset = {(r["features"], r["threshold"]): 100 * r[metric]
                      for r in rows if r["distribution"] == dist}
            values = np.array([[subset[name, t] for t in THRESHOLDS] for name in CLI_FEATURE_SETS])
            im = ax.imshow(values, vmin=0, vmax=100, cmap="viridis", aspect="auto")
            ax.set_xticks(range(len(THRESHOLDS)), labels=[str(t) for t in THRESHOLDS])
            ax.set_yticks(range(len(CLI_FEATURE_SETS)), labels=list(CLI_FEATURE_SETS))
            ax.set_xlabel("Anomaly threshold")
            ax.set_title(f"{split.capitalize()}  |  {dist.capitalize()}")
            for (y, x), value in np.ndenumerate(values):
                ax.text(x, y, f"{value:.0f}", ha="center", va="center", fontsize=8,
                        color="black" if value >= 58 else "white")
    fig.suptitle(f"{metric.upper()} (%)  |  feature and threshold comparison", fontsize=17)
    fig.colorbar(im, ax=axes.ravel().tolist(), shrink=0.82)
    fig.savefig(OUT / f"{metric}.png", dpi=110)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    train, labels = load_raw_data("training.csv")
    folds = []
    for month in range(7, 13):
        start = f"2021-{month:02d}"
        past = [i for i, row in enumerate(train) if row[0] < start]
        current = [i for i, row in enumerate(train) if row[0].startswith(start)]
        folds.append((past, [train[i] for i in current], [labels[i] for i in current]))
    validation = run_split(train, labels, folds, "validation")
    best = max(validation, key=lambda r: (r["f1"], r["precision"]))
    test, targets = load_raw_data("testing.csv")
    held_out = run_split(train, labels, [(range(len(train)), test, targets)], "test")
    for metric in METRICS:
        draw(metric, {"validation": validation, "test": held_out})
    print("Validation selection:", best)
    print("Corresponding test:", next(r for r in held_out if all(
        r[k] == best[k] for k in ("features", "distribution", "threshold"))))


if __name__ == "__main__":
    main()
