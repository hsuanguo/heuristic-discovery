# When does a simpler geometric model improve homography estimation?

**Evidence level** — Independently Tested

## Abstract

The frozen estimator reached **73.04% AUC@5** on 560 HPatches image pairs
with fixed RootSIFT matches, 3.99 percentage points above the best PoseLib
setting tested. Allowing simpler geometric models helped mainly under
illumination changes. The candidate was slower and did not lead on viewpoint
changes. The evidence level applies to this cross-dataset test. The archived
reruns document internal checks only.

## Problem

Given noisy point matches between two images of a plane, estimate one 3×3
matrix that maps the first image into the second. How much accuracy can a
solver gain under a fixed input and proposal budget? In particular, when
both images share nearly the same geometry, does estimating all eight
projective degrees of freedom add avoidable error?

The [contracts](CONTRACT.md) prioritize the primary accuracy metric within
each round. They set no latency limit, tie tolerance or weighted tradeoff
between accuracy and runtime.

## Related Work

Round 1 used the [MAGSAC++ benchmark data](https://github.com/danini/magsac/tree/d259f8b3a8925025e45667241fb68629b07603bb/data/homography)
and compared the candidate with OpenCV consensus methods, PoseLib and
DEGENSAC. Round 2 added [SupeRANSAC](https://github.com/danini/superansac)
and tested transfer to [HPatches](https://github.com/hpatches/hpatches-dataset).
All scores below come from the local protocols. Published scores from
different feature pipelines or benchmarks are outside this comparison.

## Human–AI Collaboration

The study used Heuristic Discovery. The [contracts](CONTRACT.md) record
the design decisions and the [development ledger](lab/results/experiments.jsonl)
records the trials. The archive does not identify the agent or model version,
or attribute individual hypotheses, implementations or reviews to a human
or an AI. This retrospective report leaves that division of work unknown.

## Discovery Process

Round 1 varied how to sample and rank matches while always fitting a full
projective model. Of 100 development configurations, 97 finished. The first
direct sampler scored 1.8793 against 1.3208 for `graph-only@10` (lower is
better), and the other three direct runs stopped. Spatial coverage and
learned ranking also fell short. The selected graph method placed third of
ten on the EVD test.

Round 2 reopened the choice of model. It used all 27 prior scenes for
development and 20 synthetic cases to check model selection. On the real
development scenes, the errors-in-variables (EIV) hierarchy scored 1.2754
against 1.3010 for its projective-only variant. The study froze
`eiv-pose-nestedTrue-balance0` before scoring HPatches. The
[development archive](round2/results/raw-results.zip) contains both trials
in `dev_eiv.json`. That freeze ended the bounded search. The interpretation
that simpler models help mainly on illumination pairs comes from the
subsequent test.

## Method

The [round 1 solver](lab/candidate.py) ranks correspondences by neighborhood
agreement and descriptor quality, runs two PROSAC searches and refines each
proposal with weighted and robust least squares. It keeps the proposal with
the strongest soft consensus.

The [round 2 solver](round2/adaptive.py) scores a Gaussian inlier and uniform
outlier mixture. For a match with local projection Jacobian `J`, the
[EIV model](round2/eiv.py) uses covariance proportional to `I + J Jᵀ` to
account for coordinate noise in both images. For `n` distinct matches and
`k` geometric parameters, the score subtracts `0.5 × k × log(n)` from the
log likelihood relative to uniform outliers.

```text
Deduplicate matches and request two PoseLib proposals (4 px and 12 px).
Score those proposals and identity, retaining the best two starting points.
For each start, fit translation, similarity, affine and projective models
    using posterior inlier weights, updating weights after each fit.
Refine projective fits with nonlinear least squares.
Return the highest scoring transformation seen across all stages.
```

The selected method fits each image pair at inference time. It needs no
trained weights. The [Python requirements](requirements-py312.txt) include
PoseLib, NumPy and SciPy.

## Experimental Setup

Both [protocols](CONTRACT.md) forbid label, scene ID and pixel access by the
candidate. Round 1 split the 20,000 requested hypothesis budget into 12,000
and 8,000. Round 2 used 9,000 and 11,000. The cap excludes refinement, so
methods can incur different compute costs. Both evaluators assign 1,000 px
to a failed estimate and cap larger errors at that value.

- **Round 1.** Select on 19 scenes and evaluate on eight EVD scenes with
  20 seeds each. Minimize the mean of `log(1 + forward RMSE in pixels)`.
- **Round 2.** Exclude four sequences for possible overlap before evaluation.
  Use up to 1,000 fixed mutual RootSIFT matches per pair. Average the
  projection error of the four reference corners to obtain `e` in pixels.
  AUC@5 is the mean of `max(1 − e/5, 0)` across five pairs per sequence
  for 57 illumination and 55 viewpoint sequences.

The archived reports use 10,000 paired bootstrap resamples of scenes or
sequences. Seeds and pairs within one scene share the same resampling unit.
The [round 1 controls](lab/test_lab.py) check for excluded validation
matches in the Homogr inputs. The [round 2 controls](round2/test_round2.py)
include an incorrect translation of 100 px that must produce 100 px error.

## Results

**[Round 1](lab/REPORT.md).** On EVD the graph solver scored 1.2824 against
1.2109 for PoseLib@12. The paired difference was +0.0715 (95% interval
−0.0011 to +0.1725). It won on two of eight scenes and took a median
38.82 ms per estimate against 7.03 ms for PoseLib.

**[Round 2](round2/REPORT.md).** The hierarchy achieved the highest AUC@5
and had the longest median estimation time.

![HPatches AUC@5 versus median estimation time. The hierarchy scores 73.04% in 115.87 ms per pair, compared with 69.05% in 3.19 ms for PoseLib at 8 pixels.](figures/tradeoff.svg)

*Figure 1. Each point represents one of the [14 configurations](round2/results/summary.json)
on the same 560 HPatches pairs. Time excludes feature extraction and uses a
logarithmic scale. The table gives selected results, with AUC in percent.*

| Method | AUC@5 | Illumination | Viewpoint | Median ms/pair |
|---|---:|---:|---:|---:|
| EIV hierarchy | **73.04** | **84.27** | 61.40 | 115.87 |
| EIV projective only | 69.29 | 76.89 | 61.42 | 60.12 |
| PoseLib@8 | 69.05 | 76.70 | 61.12 | 3.19 |
| SupeRANSAC@5 | 68.79 | 76.69 | 60.60 | 22.40 |
| PoseLib@12 | 68.55 | 75.56 | 61.28 | 3.09 |
| PROSAC@8 | 68.41 | 74.77 | **61.82** | **0.75** |
| Round 1 graph solver | 68.13 | 75.90 | 60.08 | 58.65 |

The gain over PoseLib@12, selected on development data, was 4.49 percentage
points (95% interval 2.68 to 6.71). Against PoseLib@8, the strongest PoseLib
setting observed on HPatches, the hierarchy won 84 of 112 sequences and
gained 3.99 points (2.30 to 6.09). The subgroup gains were 7.57 points on
illumination and 0.28 on viewpoint changes. The latter interval included zero.

## Ablation Study

![Against projective-only EIV, the hierarchy improved AUC@5 on 55 of 57 illumination sequences. Of 55 viewpoint sequences, one improved, 53 tied and one regressed.](figures/ablation.svg)

*Figure 2. Each mark compares the two methods on one HPatches sequence,
averaging its five pairs before comparing unrounded scores. The right column
shows the average change within each group. Illumination sequences gained
7.38 percentage points on average. Most viewpoint sequences tied.*

Disabling nested selection while keeping the EIV model and proposal settings
fixed reduced AUC@5 by 3.74 points (95% interval 2.19 to 5.75). The solver
[chose a simpler model](results/README.md) for **258 of 285 illumination
pairs** and **4 of 275 viewpoint pairs**. Relative to projective-only
EIV, enabling the hierarchy changed viewpoint AUC@5 by −0.02 points. These
results support model selection for the tested illumination regime. This
ablation does not isolate the contribution of the EIV noise model itself.

## Limitations

Both datasets are public. Possible source-image overlap remains after the
four exclusions. The comparison covers fixed matches, with no end-to-end
or official leaderboard evaluation. The archived evaluator shared arrays
across methods. Future comparisons should [isolate each method](round2/README.md#isolate-inputs-in-new-comparisons).
Concurrent workers, Python versions and native implementations limit timing
comparisons. The timers exclude feature extraction. Round 1 includes error
scoring in the timer, whereas round 2 times only estimation. The archive
gives no total search cost, peak memory or deployment
size. SupeRANSAC exposes no random seed and required a documented
[adapter repair](round2/results/super_adapter_repair.md).

## Reproducibility

Use the [offline check](REPRODUCTION.md#check-the-archived-scores) to
recompute the primary scores from all 1,600 EVD and 7,840 HPatches rows.
The [round 1](lab/README.md) and [round 2](round2/README.md) instructions
cover data, dependencies, manifests and execution. Round 1 used seeds
`713 + 71i` for `i = 0…19` on EVD. The round 2 evaluator used base seed
713 where supported. The [figure commands](REPRODUCTION.md#regenerate-the-figures)
use the archived measurements directly.

The [clean-environment check](REPRODUCTION.md) matched all 1,600 EVD errors
and 1,120 HPatches errors for the hierarchy and PoseLib@8. No independent
third-party reproduction is documented. The remaining 12 HPatches
configurations and runtime measurements were outside that rerun.

## Conclusion

Retain the hierarchy as an accuracy option for workloads like the tested
mixture. The evidence does not support replacing faster solvers for
viewpoint-heavy or latency-sensitive workloads. The next test should
measure both accuracy and latency on fresh viewpoint sequences, with
each solver running in isolation.
