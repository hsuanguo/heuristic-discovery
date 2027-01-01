"""Paired squared-error differences on the public development trials."""
from math import sqrt
from pathlib import Path
from statistics import mean, median, stdev
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmark import REGIMES, SEEDS, TRIALS, data, estimate


def main():
    print("regime baseline changed_vs_mean mean_difference standard_error")
    for offset, (regime, contamination) in enumerate(REGIMES.items()):
        first = SEEDS["dev"] + 10000 * offset
        differences = {"mean": [], "median": []}
        changed = 0
        for seed in range(first, first + TRIALS):
            truth, samples = data(seed, contamination)
            average = mean(samples)
            clipped = estimate(samples.copy())
            changed += clipped != average
            loss = (clipped - truth) ** 2
            differences["mean"].append(loss - (average - truth) ** 2)
            differences["median"].append(loss - (median(samples) - truth) ** 2)
        for baseline, values in differences.items():
            error = stdev(values) / sqrt(len(values))
            print(regime, baseline, changed, f"{mean(values):+.6f}", f"{error:.6f}")


if __name__ == "__main__":
    main()
