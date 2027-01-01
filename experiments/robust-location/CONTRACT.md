# Robust location experiment contract

**Retrospective reconstruction.** This document describes the published
[benchmark](benchmark.py) and the illustrative `clip-dev` trial in the
[example ledger](../../skills/heuristic-discovery/assets/experiments.jsonl.example).
The [ledger notes](../../skills/heuristic-discovery/references/experiment-integrity.md#checking-a-ledger)
confirm that the prediction and adoption rule were written after the experiment.

## Task and comparison

- Estimate one location from 41 observations. Each method receives a separate
  copy of the same samples. The estimator has no access to the truth or seed.
- Compare the [clipped mean](candidate.py) to the ordinary mean and median.
  No fitting or external data are involved.
- Require a finite real estimate and finite squared error for every trial.
  An exception, boolean, invalid estimate or overflow aborts the run.
- Minimize mean squared error (MSE) separately in each regime. Each trial
  counts once. The evaluator calculates the mean of 300 squared errors per cell.

## Public inputs

For each seed, draw the truth uniformly from −10 to 10. Add independent
standard Gaussian noise to each observation. With probability *p* per
observation, also add a uniformly sampled magnitude from 8 to 20 with a
random sign. Use the following inclusive seed ranges.

| Regime | p | Development | Public holdout |
|---|---:|---|---|
| Clean | 0 | 1000–1299 | 987000–987299 |
| Mild | 0.05 | 11000–11299 | 997000–997299 |
| Contaminated | 0.20 | 21000–21299 | 1007000–1007299 |

## Decision rule for the demonstration

Use the contaminated development trials only. The hypothesis requires
strictly lower MSE than the mean. Adoption requires strictly lower MSE than
**both** controls. Count a trial as active when clipping changes the estimate
relative to the ordinary mean. No tolerance or uncertainty threshold was set.

One full split evaluates three methods on 900 trials. The original search
budget and deployment limits are unknown. The [reproduction guide](REPRODUCTION.md)
requires freezing the files before the public holdout. Both seed panels
are exposed, so independent confirmation would require new, isolated trials.
