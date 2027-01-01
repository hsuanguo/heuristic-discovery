# Round 1: Robust homography estimation

**Conclusion: not SOTA.** The frozen candidate ranked third among ten locally tested configurations according to the prespecified mean log(1 + RMSE) metric on eight held-out EVD scenes with twenty estimates per scene. It outperformed seven of nine reference configurations but did not beat PoseLib. Its measured runtime was substantially slower than modern C++ estimators.

## Evaluation contract

We use fixed tentative point correspondences from real images. No pixels, annotation labels, or scene IDs are passed to the estimator. Homogr manual validation matches are excluded from input; EVD correspondences are ranked by the supplied descriptor match ratio. Nineteen development scenes (fourteen Homogr and five EVD) and eight held-out EVD scenes were used; adam and graf were excluded as potential overlaps. Labels are publicly available, so this is not a private sealed evaluation. No holdout errors were used for selection in this round.

Development used three estimates per scene; final evaluation used twenty. All methods were given a requested maximum of 20,000 minimal hypotheses, allowing library early stopping. Single-threaded estimators, without feature extraction. The data are from the authors' [CVPR 2020 MAGSAC++ benchmark](https://openaccess.thecvf.com/content_CVPR_2020/papers/Barath_MAGSAC_a_Fast_Reliable_and_Accurate_Robust_Estimator_CVPR_2020_paper.pdf), Homogr/EVD (commit d259f8b3a8925025e45667241fb68629b07603bb). Our split and preprocessing differ from the full published protocol, so the published scores are not directly comparable.

## Measured held-out results

Lower is better for the primary mean log(1 + RMSE); average RMSE is capped at 1,000 px. Repeats are equal per scene. Median observed local latency is affected by implementation language and concurrent work; it is not an optimized throughput benchmark.

| Method (development-selected threshold) | Primary score ↓ | Median RMSE (px) ↓ | Mean RMSE (px) ↓ | <5 px | Median time (ms) |
|---|---:|---:|---:|---:|---:|
| PoseLib@12 | 1.2109 | 2.462 | 2.501 | 100.0% | 7.03 |
| PoseLib-PROSAC@8 | 1.2658 | 2.419 | 2.788 | 87.5% | 8.57 |
| **Graph-only (candidate)** | 1.2824 | 2.462 | 2.829 | 100.0% | 38.82 |
| USAC_ACCURATE@12 | 1.2833 | 2.808 | 2.780 | 100.0% | 4.71 |
| USAC_MAGSAC@5 | 1.3085 | 2.867 | 2.899 | 100.0% | 2.76 |
| USAC_PROSAC@8 | 1.3145 | 2.605 | 2.956 | 100.0% | 1.71 |
| DEGENSAC@5 | 1.3302 | 3.411 | 2.963 | 100.0% | 3.77 |
| USAC_DEFAULT@5 | 1.3813 | 3.275 | 3.284 | 87.5% | 5.90 |
| USAC_FAST@5 | 1.6171 | 3.257 | 7.131 | 75.0% | 1.21 |
| RANSAC@3 | 1.6495 | 4.865 | 4.965 | 50.0% | 497.14 |

## Selected algorithm

1. Remove exact duplicate correspondences.
2. Construct local distance graphs in both image coordinate spaces. Normalize by neighborhood radius and use cross-image locality agreement, plus available descriptor ratios, to rank tentative matches.
3. Run two geometry-guided PROSAC stages, with thresholds of 10 and 5 px and requested iteration caps of 12,000 and 8,000.
4. Refine with weighted DLT and robust soft-L1 nonlinear forward reprojection.
5. Select the model by soft consensus support.

This is a heuristic hybrid of OpenCV, NumPy, and SciPy, not a reinvention of every RANSAC component.

## Failed directions

| Branch | Best development primary score (↓) | Decision |
|---|---:|---|
| Graph guidance / no-graph comparison | 1.3208 | Graph-only selected |
| Spatial coverage regularization | 1.3262 | Rejected |
| Ranked proposal subsets | 1.3252 | Rejected |
| Direct vectorized four-point sampling | 1.8793 | Rejected; remaining runs stopped |
| Symmetric residual and adaptive refinement | 1.4029 | Rejected |
| Learned scoring (leave-one-scene-out) | 1.5074 | Rejected |

Development results: best DEGENSAC 1.3190, best MAGSAC++ 1.3333, selected candidate 1.3208. The cafe development scene contains a competing match cluster larger than the annotated plane; maximum support can select the wrong model. Spatial coverage can help but does not resolve all ambiguities. Direct sampling underperformed and was expensive, so the remaining configurations were stopped.

## Paired scene-level uncertainty

10,000 bootstrap resamples use the scene as the independent unit, not each random seed. Differences are candidate minus baseline; negative favors the candidate. With only eight independent scenes, these intervals are exploratory.

| Baseline | Mean difference | 95% scene bootstrap interval | Scenes won |
|---|---:|---:|---:|
| USAC_MAGSAC@5 | -0.0260 | [-0.0818, +0.0336] | 5/8 |
| DEGENSAC@5 | -0.0478 | [-0.1496, +0.0559] | 5/8 |
| PoseLib@12 | +0.0715 | [-0.0011, +0.1725] | 2/8 |

## Reproducibility and limitations

- 97 development configurations completed (54 baseline settings, 39 heuristic settings, 4 ranking regularization settings); three direct sampling settings did not complete. The ten frozen configurations generated 1,600 evaluations. An additional 160 candidate errors were reproduced exactly.
- Three integrity tests passed: manual validation points excluded, known forward homography, and wrong-model negative control. Freeze manifests verified.
- The large-scale HEB benchmark, independent VSAC/GC-RANSAC implementations, end-to-end feature matching and official submissions were not evaluated.
- Further advances require larger independent scenes, better treatment of competing planes, and lower compute costs. The used EVD holdout is no longer independent for later adaptive experiments.

See [README.md](README.md), the frozen manifests and [summary.json](results/summary.json). Extract [raw-results.zip](results/raw-results.zip) into the results directory to inspect the original per-trial files.
