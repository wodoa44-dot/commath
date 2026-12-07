"""Compare feature likelihoods at the same split and decision threshold."""
import csv
from pathlib import Path

from bayes import CLI_FEATURE_SETS, load_raw_data, metrics, predict, training


def main():
    train, labels = load_raw_data("training.csv")
    test, answers = load_raw_data("testing.csv")
    threshold = 0.8
    rows = []
    for name, features in CLI_FEATURE_SETS.items():
        for distribution in ("gaussian", "uniform"):
            model = training(train, labels, features, distribution)
            predictions = [predict(row, model, threshold) for row in test]
            rows.append(dict(features=name, distribution=distribution, threshold=threshold,
                             **metrics(predictions, answers)))

    path = Path("results/distribution_comparison.csv")
    path.parent.mkdir(exist_ok=True)
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(path)


if __name__ == "__main__":
    main()
