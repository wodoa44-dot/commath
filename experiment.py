"""Run chronological validation on 2021, then evaluate the selected model on 2022."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from bayes import FEATURE_SETS, load_raw_data, metrics, predict, training

THRESHOLDS = (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)


def write_rows(name, rows):
    with (Path("results") / name).open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def main():
    Path("results").mkdir(exist_ok=True)
    rows, labels = load_raw_data("training.csv")
    trials = []
    for name, features in FEATURE_SETS.items():
        predictions = {threshold: [] for threshold in THRESHOLDS}
        answers = []
        # June contains the first positive labels. Validate July onward, month by month.
        for month in range(7, 13):
            start = f"2021-{month:02d}"
            end = f"2021-{month + 1:02d}" if month < 12 else "2022-01"
            past = [i for i, row in enumerate(rows) if row[0] < start]
            future = [i for i, row in enumerate(rows) if start <= row[0] < end]
            model = training([rows[i] for i in past], [labels[i] for i in past], features)
            answers.extend(labels[i] for i in future)
            for threshold in THRESHOLDS:
                predictions[threshold].extend(predict(rows[i], model, threshold) for i in future)
        for threshold in THRESHOLDS:
            trials.append(dict(features=name, threshold=threshold,
                               **metrics(predictions[threshold], answers)))
        plt.plot(THRESHOLDS, [row["f1"] for row in trials if row["features"] == name],
                 marker="o", label=name)
    write_rows("validation.csv", trials)
    plt.xlabel("Anomaly probability threshold")
    plt.ylabel("Pooled validation F1")
    plt.title("2021 expanding-window validation")
    plt.legend()
    plt.tight_layout()
    plt.savefig("results/thresholds.png", dpi=150)
    plt.close()

    best = max(trials, key=lambda row: (row["f1"], row["precision"]))
    features, threshold = best["features"], best["threshold"]
    model = training(rows, labels, FEATURE_SETS[features])
    test, targets = load_raw_data("testing.csv")
    predictions = [predict(row, model, threshold) for row in test]
    final = dict(features=features, threshold=threshold, **metrics(predictions, targets))
    write_rows("test.csv", [final])
    print("Validation:", best)
    print("Test:", final)


if __name__ == "__main__":
    main()
