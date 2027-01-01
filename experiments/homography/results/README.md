# Archived measurements

| Round | Primary metric | Summary | Per-trial archive |
|---|---|---|---|
| EVD | Mean log(1 + RMSE), lower is better | [10 configurations](../lab/results/summary.json) | [1,600 estimates](../lab/results/raw-results.zip) in `final_test.json` |
| HPatches | AUC@5, higher is better | [14 configurations](../round2/results/summary.json) | [7,840 estimates](../round2/results/raw-results.zip) in `combined_hpatches.json` |

## Which models did the frozen hierarchy choose?

The [archive check](../src/check_archive.py) groups the chosen model for
`eiv-pose-nestedTrue-balance0` by HPatches sequence type. Each image pair
contributes once. A selection counts the solver's decision, regardless of
whether the simpler model improved the error on that pair.

| Change | Identity | Translation | Similarity | Affine | Projective | Simpler than projective |
|---|---:|---:|---:|---:|---:|---:|
| Illumination | 82 | 100 | 57 | 19 | 27 | 258 / 285 |
| Viewpoint | 0 | 0 | 3 | 1 | 271 | 4 / 275 |

See the [ablation study](../REPORT.md#ablation-study) for the effect on
accuracy and the [reproduction guide](../REPRODUCTION.md) for verification.
