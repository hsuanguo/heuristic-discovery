#!/usr/bin/env python3
"""Public synthetic example. The holdout seeds are visible, not secret."""
import argparse
import json
from math import isfinite
from numbers import Real
from pathlib import Path
import random
from statistics import mean, median
import sys

from candidate import estimate

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills/heuristic-discovery/scripts"))
from freeze import verify

REGIMES = {"clean": 0.0, "mild": 0.05, "contaminated": 0.2}
SEEDS = {"dev": 1000, "holdout": 987000}
TRIALS = 300
SAMPLES = 41


def data(seed, contamination):
    rng = random.Random(seed)
    truth = rng.uniform(-10, 10)
    samples = []
    for _ in range(SAMPLES):
        x = truth + rng.gauss(0, 1)
        if rng.random() < contamination:
            x += rng.choice((-1, 1)) * rng.uniform(8, 20)
        samples.append(x)
    return truth, samples


def evaluate(split):
    metrics = {}
    methods = {"mean": mean, "median": median, "clipped_mean": estimate}
    for offset, (name, contamination) in enumerate(REGIMES.items()):
        errors = {name: [] for name in methods}
        for i in range(TRIALS):
            truth, samples = data(SEEDS[split] + offset * 10000 + i, contamination)
            for method, fn in methods.items():
                try:
                    value = fn(samples.copy())
                    if isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value):
                        raise ValueError("expected a finite real estimate")
                    loss = (float(value) - truth) ** 2
                    if not isfinite(loss):
                        raise ValueError("non-finite squared error")
                except Exception as exc:
                    raise ValueError(f"{method} failed on {name} trial {i + 1}: {exc}") from exc
                errors[method].append(loss)
        metrics[name] = {method: mean(losses) for method, losses in errors.items()}
    return {"split": split, "test_is_secret": False, "trials_per_regime": TRIALS,
            "samples_per_trial": SAMPLES, "metric": "mean_squared_error (lower is better)",
            "results": metrics}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--split", choices=SEEDS, default="dev")
    p.add_argument("--manifest", type=Path)
    a = p.parse_args()
    if a.split == "holdout":
        if a.manifest is None:
            p.error("Holdout demonstration requires --manifest")
        try:
            data = verify(ROOT, a.manifest)
            paths = {f["path"] for f in data["files"]}
            demo = Path(__file__).resolve().parent.relative_to(ROOT).as_posix()
            required = {f"{demo}/candidate.py", f"{demo}/benchmark.py",
                        "skills/heuristic-discovery/scripts/freeze.py"}
            if not required.issubset(paths):
                raise ValueError("Manifest must cover candidate, benchmark and freeze helper")
        except (OSError, ValueError) as exc:
            p.error(str(exc))
    try:
        print(json.dumps(evaluate(a.split), indent=2, allow_nan=False))
    except ValueError as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
