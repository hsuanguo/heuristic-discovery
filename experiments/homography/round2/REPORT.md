# Round 2: Hierarchical errors-in-variables consensus

**First among the locally evaluated fixed-input HPatches configurations.** The frozen candidate reached **73.04% AUC@5** on 112 scenes and 560 image pairs, outperforming all 13 reference configurations. These include SupeRANSAC (2025), PoseLib, OpenCV MAGSAC++, DEGENSAC, the previous graph candidate, and a no-model-reduction ablation. This is a controlled fixed-RootSIFT evaluation, not a global end-to-end matching SOTA claim.

## Structural change

Round 1 fixed the problem representation as an eight-degree-of-freedom projective transform and explored sampling and scoring. Round 2 changes the representation and noise model:

1. Select from five nested geometric models: identity, translation, similarity, affine, projective. Apply a BIC-style complexity penalty.
2. Estimate an inlier Gaussian plus uniform outlier mixture for each candidate; EM updates inlier probabilities and noise scale.
3. Propagate coordinate noise in both images using the local mapping Jacobian to obtain a heteroscedastic errors-in-variables (EIV) metric. Model evidence accounts for both residuals and covariance determinant.
4. Generate two PoseLib hypotheses with 4 and 12 px thresholds and requested caps of 9,000 and 11,000 iterations. Use posterior-weighted fitting and model evidence for selection. The procedure sees coordinates and residuals, not scene identifiers, reference homographies, or illumination/viewpoint labels.

## Test protocol

The full official HPatches sequence archive (1.28 GB) was downloaded from the [dataset authors](https://github.com/hpatches/hpatches-dataset). Archive SHA-256: `99cf7e1ca167896eb4ca2fe3d903beff6566243a3c0c8e07a13a2596648ad670`. Four of 116 sequences were conservatively excluded before scoring because of possible overlap with previous data: v_adam, v_boat, v_there, and v_graffiti (possible alias for graf). The remaining 112 sequences comprise 57 illumination scenes and 55 viewpoint scenes, yielding 560 image pairs. Zero original-source overlap is not guaranteed. No HPatches test errors were used for model or threshold selection. All 27 previously evaluated Homogr/EVD scenes are development data in this round, plus 20 synthetic development cases for hierarchical model-selection checks.

All methods receive the same fixed RootSIFT correspondences: mutual nearest neighbors, ratio ≤ 0.95, features extracted at a longest side of at most 1,200 px and coordinates converted back to original pixels, at most 1,000 matches per pair. Every configuration has a requested cap of 20,000 minimal hypotheses, although iteration cost differs by implementation. The primary metric is normalized corner-error AUC@5, computed as the mean of max(1 − corner_error/5, 0). Corner error compares four reference-image corners transformed by the prediction and the ground truth; failures receive 1,000 px. Each sequence has five image pairs; uncertainty uses sequence-level resampling.

## Final results (%)

| Method | AUC@1 ↑ | AUC@3 ↑ | AUC@5 ↑ | Illumination AUC@5 | Viewpoint AUC@5 | Median error (px) ↓ |
|---|---:|---:|---:|---:|---:|---:|
| **EIV-Hierarchy (candidate)** | 38.12 | 62.69 | 73.04 | 84.27 | 61.40 | 0.727 |
| eiv-pose-nestedFalse-balance0 | 29.42 | 57.66 | 69.29 | 76.89 | 61.42 | 0.902 |
| PoseLib@8 | 28.81 | 57.41 | 69.05 | 76.70 | 61.12 | 0.917 |
| SupeRANSAC@5 | 28.47 | 56.76 | 68.79 | 76.69 | 60.60 | 0.963 |
| PoseLib@5 | 29.78 | 57.18 | 68.60 | 77.44 | 59.43 | 0.880 |
| PoseLib@12 | 27.49 | 56.55 | 68.55 | 75.56 | 61.28 | 0.938 |
| PROSAC@8 | 26.08 | 55.47 | 68.41 | 74.77 | 61.82 | 1.004 |
| R1-Graph-only | 26.60 | 55.94 | 68.13 | 75.90 | 60.08 | 0.993 |
| MAGSAC@5 | 25.94 | 55.17 | 67.75 | 74.69 | 60.56 | 1.022 |
| SupeRANSAC@3 | 29.56 | 56.19 | 67.57 | 77.16 | 57.62 | 0.927 |
| MAGSAC@3 | 26.04 | 54.83 | 67.27 | 74.81 | 59.45 | 1.013 |
| PoseLib@3 | 30.37 | 55.64 | 66.99 | 77.34 | 56.26 | 0.908 |
| USAC_ACCURATE@12 | 23.99 | 53.16 | 66.08 | 71.80 | 60.15 | 1.090 |
| DEGENSAC@5 | 20.67 | 45.75 | 59.39 | 66.40 | 52.14 | 1.514 |

## Paired sequence-level differences

Differences in AUC@5 are candidate minus baseline in percentage points. The 95% intervals come from 10,000 paired scene bootstrap resamples; five images in one sequence are not counted as five independent scenes. The highest observed reference score was PoseLib@8, while PoseLib@12 was the configuration independently selected by old development data; both are reported.

| Baseline | Overall gain (pp) | 95% interval | Sequences won | Viewpoint gain (pp) |
|---|---:|---:|---:|---:|
| PoseLib@8 | +3.99 | [+2.30, +6.09] | 84/112 | +0.28 |
| PoseLib@12 | +4.49 | [+2.68, +6.71] | 85/112 | +0.12 |
| SupeRANSAC@5 | +4.25 | [+2.57, +6.24] | 83/112 | +0.81 |
| SupeRANSAC@3 | +5.47 | [+3.69, +7.51] | 94/112 | +3.78 |
| PROSAC@8 | +4.63 | [+2.73, +6.92] | 77/112 | -0.42 |
| eiv-pose-nestedFalse-balance0 | +3.74 | [+2.19, +5.75] | 56/112 | -0.02 |

## What the result establishes

- Against the best observed reference, PoseLib@8, all-scene AUC@5 gained 3.99 percentage points (95% sequence bootstrap interval [2.30, 6.09]); against SupeRANSAC@5 the gain was 4.25 pp [2.57, 6.24].
- **The gain is concentrated in the illumination subset.** Compared with PoseLib@8, illumination gains 7.57 pp while viewpoint gains only 0.28 pp with an interval crossing zero. PROSAC@8 leads the viewpoint subset at 61.82%, compared with 61.40% for the candidate. This is not a universal geometry SOTA claim.
- Disabling structural model reduction lowers AUC@5 from 73.04% to 69.29%. The chosen models were 82 identity, 100 translation, 60 similarity, 20 affine and 298 projective. Model structure selection is the main effective mechanism of this round.
- The observed median per-pair runtime under parallel local evaluation was approximately 116 ms for the candidate, 3.2 ms for PoseLib@8 and 22.4 ms for SupeRANSAC@5. Different Python versions, CPU concurrency, and implementation languages limit interpretation. The candidate is not a latency champion.
- SupeRANSAC 1.0 used its published Python 3.11 wheel in an isolated environment. The first adapter aborted on files whose encoding did not match its strict PPM-header assumption. The corrected adapter used Pillow to read actual image dimensions. Both complete reference runs were restarted without modifying the candidate, metric, inputs, split or thresholds.
- The official large-scale HEB protocol has not been evaluated, nor have end-to-end matching approaches using neural features. Independent unseen scenes and stronger-viewpoint tests are the next research step. HPatches results must not be used for later tuning and then presented as an independent evaluation.

Four unit tests passed: identity and translation model selection from observations, EIV invariance under homography matrix scaling, and a wrong-model negative control. The frozen configuration and all 560 correspondence file hashes verified. The final comparison comprises 14 configurations × 560 = 7,840 paired-input evaluations. All per-pair and development metrics are preserved in [raw-results.zip](results/raw-results.zip), with compact [summary.json](results/summary.json). Reproduction and exact dependency versions are in [README.md](README.md).
