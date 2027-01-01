# Robust homography estimation — contract index

This retrospective index points to the protocols recorded before each
evaluation. The original contracts and manifests govern the two rounds.
The rounds use different data and objectives, so their scores cannot be
subtracted from each other.

## Shared constraints

Estimate a single 3×3 transformation from fixed tentative point matches.
The estimator cannot use pixels, scene identifiers, ground truth or external
models. Each method can request up to 20,000 minimal hypotheses per estimate.
Early stopping is allowed. Measure runtime separately from accuracy. Both
evaluators cap the error at 1,000 pixels and assign that error to failures.
Neither contract sets a deployment latency threshold.

## Round 1 — Homogr and EVD

- [Original contract](lab/CONTRACT.md) and [evaluator](lab/benchmark.py)
- Select configurations on 14 Homogr and five EVD scenes. Evaluate on the
  eight remaining eligible EVD scenes with 20 seeds per scene. The original
  study inspected label counts before splitting. It reports no use of test
  scores in selection.
- Minimize mean `log(1 + forward reprojection RMSE)` with equal scene weight.
  Report error distributions, success rates and timing alongside the primary
  score.
- The [protocol freeze](lab/results/protocol.freeze.json) covers the contract
  and evaluator. The [final freeze](lab/results/final.freeze.json) also
  covers the candidate, baseline adapter and [configurations](lab/results/final_configs.json).

## Round 2 — Transfer to HPatches

- [Original contract](round2/CONTRACT.md) and [evaluator](round2/evaluate.py)
- Treat all 27 previously evaluated scenes as development data. Select one
  candidate before inspecting HPatches scores. Use the 112 eligible sequences
  with the [same fixed RootSIFT matches](round2/results/match_manifest.json)
  for each method. Group paired comparisons by sequence.
- Maximize normalized corner-error AUC up to five pixels. Report illumination
  and viewpoint results separately, secondary error thresholds and timing.
- The [final freeze](round2/results/final.freeze.json) covers the protocol,
  code, input hashes, [12 main configurations](round2/results/final_configs.json)
  and [two SupeRANSAC thresholds](round2/results/super_frozen.json).
  A separate [repair freeze](round2/results/super_repair.freeze.json)
  records the [image-header parsing fix](round2/results/super_adapter_repair.md).
  Both SupeRANSAC runs restarted with the original thresholds.

The public test data from both rounds are now exposed. Any new search that
uses these results needs fresh data for an independent test. See the
[task report](REPORT.md) and [reproduction instructions](REPRODUCTION.md).
