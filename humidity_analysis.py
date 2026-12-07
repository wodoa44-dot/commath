"""Summarize daily humidity by year and anomaly label (population SD)."""
import csv
from pathlib import Path
from statistics import mean, pstdev

from bayes import load_raw_data


def main():
    summary = []
    for year, filename in [(2021, "training.csv"), (2022, "testing.csv")]:
        rows, labels = load_raw_data(filename)
        for label in (0, 1):
            group = [row for row, target in zip(rows, labels) if target == label]
            for index, feature in [(4, "avg_humidity"), (5, "max_humidity"), (6, "min_humidity")]:
                values = [row[index] for row in group]
                summary.append(dict(year=year, label=label, days=len(group), feature=feature,
                                    mean=round(mean(values), 4), population_sd=round(pstdev(values), 4)))

    path = Path("results/humidity_summary.csv")
    path.parent.mkdir(exist_ok=True)
    with path.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=summary[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary)
    print("Year  Label  Days  Feature          Mean (%)  SD (pp)")
    for row in summary:
        print("{year}  {label:>5}  {days:>4}  {feature:<15}  {mean:>8.2f}  {population_sd:>7.2f}".format(**row))
    print(path)


if __name__ == "__main__":
    main()
