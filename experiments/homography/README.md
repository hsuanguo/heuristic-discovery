# Robust homography estimation

**Evidence level** — Independently Tested

[Task report](REPORT.md) · [Experiment contracts](CONTRACT.md) · [Reproduction guide](REPRODUCTION.md)

Can a solver improve planar image registration by choosing a simpler
geometric model when the matches support it? On HPatches, the frozen
solver chose a simpler model for 258 of 285 illumination pairs and just
4 of 275 viewpoint pairs. The accuracy gain came mostly from illumination
changes, and the solver took longer than the fastest alternatives.

## Results at a glance

| Round | Evaluation | Result |
|---|---|---|
| [1](lab/REPORT.md) | 8 EVD scenes with 160 estimates per configuration | Ranked third of ten on the declared primary score |
| [2](round2/REPORT.md) | 112 HPatches sequences, 560 image pairs, fixed RootSIFT matches | **73.04% AUC@5**, highest among the 14 locally tested configurations |

Round 2 treated round 1 data as development evidence. Its independent
test used a new public dataset. No third-party reproduction or official
benchmark submission is recorded.

## Check the evidence

Run the [archive check](src/check_archive.py) from the repository root with
Python 3.10+ to recompute the primary scores from the saved measurements.

```bash
python experiments/homography/src/check_archive.py
```

The [results index](results/) links the original measurements and breaks
down model choices by scene type. The original round directories preserve
relative imports and frozen paths.

- [Round 1 graph solver](lab/candidate.py) and [results](lab/results/)
- [Round 2 model selection](round2/adaptive.py), [noise model](round2/eiv.py) and [results](round2/results/)
- [Clean-environment reproduction check](REPRODUCTION.md) and [compatible Python 3.12 requirements](requirements-py312.txt)
- [Round 1 report](lab/REPORT.md) and [reproduction instructions](lab/README.md)
- [Round 2 report](round2/REPORT.md) and [reproduction instructions](round2/README.md)

The round instructions explain how to obtain source images, correspondences
and third-party software. This repository excludes those inputs.
