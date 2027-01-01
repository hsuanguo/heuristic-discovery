# Does clipping improve location estimates under contamination?

**Evidence level** — Evaluated

## Abstract

On 300 heavily contaminated development trials, clipping reduced mean
squared error (MSE) from 0.95499 to 0.14450. The median achieved 0.06043.
Clipping therefore helped the mean but failed the demonstration's rule for
adopting a replacement. All seeds were public.

## Problem

Estimate a scalar location from 41 noisy observations. Each method must
return a finite real estimate on every trial. The
[retrospective contract](CONTRACT.md) separates the effect of clipping from
the decision to deploy it and defines how failures affect scoring.

## Related Work

The [benchmark](benchmark.py) implements two standard controls using
Python's `statistics` module. The arithmetic mean uses every observation
at its original magnitude. The median uses the middle ordered observation.
The [candidate](candidate.py) combines the two ideas by limiting extreme
values before averaging. This demonstration makes no novelty claim.

## Human–AI Collaboration

The original records do not identify who chose the clipping rule, wrote
the benchmark or ran the first comparison. The project owner requested a
common reporting standard. For this retrospective report, Codex reran the
published code, checked the scores against the earlier table and computed
paired uncertainty. The original estimator and evaluator stayed unchanged.

## Discovery Process

The [example ledger](../../skills/heuristic-discovery/assets/experiments.jsonl.example)
reconstructs one trial, `clip-dev`. Its prediction was lower MSE than the
ordinary mean under heavy contamination. A tie or loss would refute it.
Adoption required beating the median too. These criteria were recorded
retrospectively. No search history establishes how the multiplier of three
was chosen. The suggested tighter threshold remains untested here.

## Method

For a vector of observations `x`, apply the following rule.

```text
m = median(x)
s = 1.4826 × median(|x − m|)
return mean(clamp(x, m − 3s, m + 3s))
```

Clamping acts on each observation. The candidate fits no parameters and
uses only the input vector and the Python standard library.

## Experimental Setup

Each trial draws a new truth, then 41 Gaussian observations centered on it.
Each sample independently receives an additional outlier with probability
0%, 5% or 20% in the clean, mild or contaminated regime. All three methods
get copies of the same data. The [contract](CONTRACT.md#public-inputs)
lists the generator and seeds. Each split has 300 trials per regime,
giving 1,800 trials across both splits. The public holdout exercises a
file freeze and a second seed range. It provides no independent validation.

## Results

![Mean squared error for the mean, clipped mean and median at three outlier probabilities. Under 20% contamination the median has the lowest error on both public splits.](figures/error.svg)

*Figure 1. Each point summarizes 300 trials. At 20% contamination, clipping
cut development error by 85% relative to the mean, yet its error was still
2.39 times the median's. The horizontal axis is logarithmic. The
[recorded scores](README.md#recorded-smoke-run) cover both public splits.*

The table gives development MSE differences, **clipped mean minus control**.
Negative values favor clipping. For each control, subtract its squared error
from the candidate's on the same trial, then average. The standard error
(SE) is the sample standard deviation of those paired differences divided
by √300. It measures simulation variability under the assumed generator.

| Regime | Difference vs mean | SE | Difference vs median | SE |
|---|---:|---:|---:|---:|
| Clean | −0.000116 | 0.000114 | −0.016958 | 0.002754 |
| Mild | −0.236171 | 0.020328 | +0.000746 | 0.002984 |
| Contaminated | −0.810498 | 0.067927 | +0.084063 | 0.012246 |

The clean difference from the ordinary mean is about one SE. The mild
difference from the median is less than one SE. Under heavy contamination,
the median had lower MSE than clipping on both development (0.06043 vs
0.14450) and the public holdout (0.05739 vs 0.13332). The [full table](README.md#recorded-smoke-run)
and [JSON outputs](results/) cover all methods and regimes.

## Ablation Study

Removing clipping gives the ordinary mean on the same observations.
Clipping changed the estimate on 62 of 300 clean trials, 275 of 300 mild
trials and all 300 contaminated development trials. The comparison isolates
the entire clipping step. It cannot separate the effects of median centering,
the scale estimate and the multiplier. The median is a separate comparator.

## Limitations

Results cover one sample size and symmetric, synthetic outliers. Both seed
panels are public, the decision criteria are retrospective and no third-party
replication is documented. The records omit the original search cost, model
tokens, deployment latency and memory use. These error measurements alone
cannot establish a runtime or resource advantage.

## Reproducibility

The [reproduction guide](REPRODUCTION.md) gives commands, dependencies and
checks for both splits, the [paired analysis](src/paired.py) and
[regenerating the figure](REPRODUCTION.md#regenerate-the-figure). A local
CPython 3.14.3 rerun matched the original Python 3.12 scores to five
decimal places. The uncertainty analysis was added during this rerun.

## Conclusion

**Hypothesis supported. Candidate rejected.** The median remains the
stronger choice for the heavily contaminated panel. A follow-up could
test a tighter clip on development data, measure its clean-data cost and
reserve unseen trials for an independent assessment.
