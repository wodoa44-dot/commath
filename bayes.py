import math
from statistics import mean, pvariance
from typing import NamedTuple
import os
import sys
import argparse
import logging

# Indices follow the starter CSV layout (date occupies index zero).
FEATURE_SETS = {
    "power": (7,),
    "weather": (1, 4),
    "combined": (1, 4, 7),
    "all_numeric": tuple(range(1, 8)),
}


# Additional feature groups for individual ablation runs. The four original
# FEATURE_SETS above still define the validation grid in experiment.py.
CLI_FEATURE_SETS = {
    **FEATURE_SETS,
    "temperature": (1, 2, 3),
    "humidity": (4, 5, 6),
    "temperature_humidity": (1, 2, 3, 4, 5, 6),
    "temperature_power": (1, 2, 3, 7),
    "humidity_power": (4, 5, 6, 7),
}


class UniformFeature(NamedTuple):
    index: int
    lower: float
    upper: float


def training(instances, labels, features=FEATURE_SETS["combined"], distribution="gaussian"):
    if distribution not in ("gaussian", "uniform"):
        raise ValueError("distribution must be gaussian or uniform")
    parameters = {}
    for label in (0, 1):
        group = [row for row, target in zip(instances, labels) if target == label]
        if not group:
            raise ValueError("Training data must contain both classes")
        distributions = []
        for index in features:
            values = [row[index] for row in group]
            if distribution == "uniform":
                lower, upper = min(values), max(values)
                if lower == upper:
                    lower -= 1e-9
                    upper += 1e-9
                distributions.append(UniformFeature(index, lower, upper))
            else:
                distributions.append((index, mean(values), max(pvariance(values), 1e-9)))
        parameters[label] = (math.log(len(group) / len(labels)), distributions)
    return parameters


def predict(instance, parameters, threshold=0.5):
    scores = []
    for label in (0, 1):
        score, distributions = parameters[label]
        for feature in distributions:
            if isinstance(feature, UniformFeature):
                if not feature.lower <= instance[feature.index] <= feature.upper:
                    score = -math.inf
                    break
                score -= math.log(feature.upper - feature.lower)
                continue
            index, center, variance = feature
            score -= 0.5 * (math.log(2 * math.pi * variance)
                            + (instance[index] - center) ** 2 / variance)
        scores.append(score)
    # Both supports missed the observation: use the empirical class priors.
    if scores == [-math.inf, -math.inf]:
        scores = [parameters[label][0] for label in (0, 1)]
    return int(scores[1] - scores[0] >= math.log(threshold / (1 - threshold)))


def metrics(predictions, answers):
    if not answers or len(predictions) != len(answers):
        raise ValueError("Expected a prediction for each answer")
    tp = sum(p == y == 1 for p, y in zip(predictions, answers))
    fp = sum(p == 1 and y == 0 for p, y in zip(predictions, answers))
    fn = sum(p == 0 and y == 1 for p, y in zip(predictions, answers))
    tn = len(answers) - tp - fp - fn
    return dict(accuracy=(tp + tn) / len(answers), precision=tp / max(1, tp + fp),
                recall=tp / max(1, tp + fn), f1=2 * tp / max(1, 2 * tp + fp + fn),
                tp=tp, fp=fp, fn=fn, tn=tn)


def report(predictions, answers):
    for name, value in metrics(predictions, answers).items():
        logging.info("%s: %s", name, format(value, ".2%") if isinstance(value, float) else value)


def load_raw_data(fname):
    instances = []
    labels = []
    with open(fname, "r") as f:
        f.readline()
        for line in f:
            tmp = line.strip().split(", ")
            tmp[1] = float(tmp[1])
            tmp[2] = float(tmp[2])
            tmp[3] = float(tmp[3])
            tmp[4] = float(tmp[4])
            tmp[5] = int(tmp[5])
            tmp[6] = int(tmp[6])
            tmp[7] = float(tmp[7])
            tmp[8] = int(tmp[8])
            instances.append(tmp[:-1])
            labels.append(tmp[-1])
    return instances, labels

def run(train_file, test_file, features, threshold, distribution="gaussian"):
    # training phase
    instances, labels = load_raw_data(train_file)
    logging.debug("instances: {}".format(instances))
    logging.debug("labels: {}".format(labels))
    parameters = training(instances, labels, features, distribution)

    # testing phase
    instances, labels = load_raw_data(test_file)
    predictions = []
    for instance in instances:
        result = predict(instance, parameters, threshold)

        if result not in [0, 1]:
            logging.error("The result must be either 0 or 1")
            sys.exit(1)

        predictions.append(result)
    
    # report
    report(predictions, labels)

def command_line_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("-t", "--training", required=True, metavar="<file path to the training dataset>", help="File path of the training dataset", default="training.csv")
    parser.add_argument("-u", "--testing", required=True, metavar="<file path to the testing dataset>", help="File path of the testing dataset", default="testing.csv")
    parser.add_argument("-l", "--log", help="Log level (DEBUG/INFO/WARNING/ERROR/CRITICAL)", type=str, default="INFO")

    parser.add_argument("--distribution", choices=("gaussian", "uniform"), default="gaussian")
    parser.add_argument("--features", choices=CLI_FEATURE_SETS, default="combined")
    parser.add_argument("--threshold", type=float, default=0.5)
    args = parser.parse_args()
    if not 0 < args.threshold < 1:
        parser.error("--threshold must be strictly between 0 and 1")
    return args

def main():
    args = command_line_args()
    logging.basicConfig(level=args.log)

    if not os.path.exists(args.training):
        logging.error("The training dataset does not exist: {}".format(args.training))
        sys.exit(1)

    if not os.path.exists(args.testing):
        logging.error("The testing dataset does not exist: {}".format(args.testing))
        sys.exit(1)

    run(args.training, args.testing, CLI_FEATURE_SETS[args.features], args.threshold, args.distribution)

if __name__ == "__main__":
    main()
