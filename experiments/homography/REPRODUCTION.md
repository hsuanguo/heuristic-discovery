# Reproduce the homography study

[Task report](REPORT.md) · [Contract index](CONTRACT.md)

## Check the archived scores

Run the [archive check](src/check_archive.py) from the repository root
with Python 3.10+. It uses only the standard library.

```bash
python experiments/homography/src/check_archive.py
```

The script checks that configurations within a round share the same
scene and seed or scene and image pair. It recomputes 10 EVD scores and
14 HPatches scores from the archived errors and checks each against the
published summary to an absolute tolerance of 1e−10. Expect 258/285
simpler models for illumination and 4/275 for viewpoint changes.
See the [results index](results/) for the inputs and counts.

This checks the arithmetic on saved rows. Rerunning the original solvers
requires the external data and dependencies below.

## Regenerate the figures

Run the [plotting script](../render_figures.py) offline with Python 3.10+
from the repository root. Add `--check` to verify the saved figures without
writing files.

```bash
python experiments/render_figures.py homography
```

- [Accuracy and time](figures/tradeoff.svg) uses the overall AUC@5 and
  median estimation time in the [round 2 summary](round2/results/summary.json).
- [Nested model selection](figures/ablation.svg) uses `combined_hpatches.json`
  from the [round 2 archive](round2/results/raw-results.zip). For each
  sequence and each EIV variant, average `max(0, 1 − corner_error / 5)`
  over five pairs. Count higher, equal and lower unrounded sequence scores
  for the hierarchy and average the paired differences by scene type.

## Rerun the estimators

Use a disposable checkout. The freeze checks compare exact bytes, so
keep the archived text files in LF format. If a check fails, inspect line
endings and file identities before proceeding. Keep the original manifests.

1. Start in `experiments/homography/lab/` for the [EVD rerun](lab/README.md#reproduce).
2. Start in `experiments/homography/` for the [HPatches rerun](round2/README.md#reproduction).
   Preparation writes a match manifest. Preserve the archived manifest for
   comparison and verify the separately frozen SupeRANSAC adapter.

## Historical clean-environment check

Date: 2026-12-31. This is a post-publication check of the original frozen
protocols, not a new candidate search or a replacement for the archived data.

The original Python 3.12 environment recorded NumPy 2.3.5 and OpenCV
4.12.0.88. OpenCV's [published wheel metadata](https://pypi.org/pypi/opencv-python-headless/4.12.0.88/json)
requires NumPy >= 2 and < 2.3 on Python 3.12. A clean installation of those
historical pins cannot resolve normally. We therefore verified a new isolated
environment with NumPy 2.2.6; the other direct package versions are unchanged.
The original environment record, frozen manifests, algorithm source, and
original raw results remain unmodified.

## Environment and checks

- Python 3.12.16, Linux x86_64; install using [requirements-py312.txt](requirements-py312.txt).
- Fresh virtual environment: pip installation succeeded; `pip check` reported
  no broken requirements. NumPy, OpenCV, SciPy, scikit-learn, DEGENSAC, and
  PoseLib imported successfully.
- All seven homography unit tests passed (three in round 1, four in round 2).
- Both round-1 freeze manifests and both round-2 freeze manifests verified
  before rerunning any benchmark.

## Round 1: MAGSAC Homogr/EVD

The upstream dataset was fetched at the recorded commit
`d259f8b3a8925025e45667241fb68629b07603bb`. All 64 archived input SHA-256
values matched. Using the frozen ten configurations and all twenty seeds on
each of the eight EVD test scenes, the 1,600 rerun RMSE values matched the
archived per-trial RMSE values exactly (maximum absolute difference 0).
Wall-clock timings were not expected to match and were not used to establish
numerical reproduction.

## Round 2: HPatches

The downloaded dataset archive matched the frozen SHA-256
`99cf7e1ca167896eb4ca2fe3d903beff6566243a3c0c8e07a13a2596648ad670`.
The unchanged feature preparation code regenerated all 560 match files
across 112 sequences. The regenerated manifest and all 560 individual NPZ
files matched the archived SHA-256 values byte for byte. This establishes
that changing the NumPy pin did not change the fixed correspondence inputs
on this validation machine.

The two headline configurations were rerun without retuning, using the
original seed, evaluator, and verified correspondence files. All 1,120
individual corner-error values matched the archived results exactly:

| Frozen configuration | Equal per-pair errors | Maximum absolute error difference | AUC@5 |
|---|---:|---:|---:|
| eiv-pose-nestedTrue-balance0 | 560/560 | 0 | 73.0376409222% |
| PoseLib@8 | 560/560 | 0 | 69.0477326179% |

This is a numerical reproduction of the two headline configurations, not a
fresh independent holdout or a new SOTA claim. The remaining round-2
configurations, including both SupeRANSAC thresholds in their separate
Python 3.11 environment, were **not rerun in this check**. The original
7,840-row archive and published comparison are unchanged. Runtime was not
reproduced, and other platforms may differ.

