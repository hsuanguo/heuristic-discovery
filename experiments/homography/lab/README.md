# Heuristic Discovery: Robust homography estimation
Research run 2026-12-31. This is a bounded, local experiment, not an official leaderboard submission. It exercises the Heuristic Discovery skill's experiment contract, baseline tuning, structural search, held-out freeze, failure memory and reproducibility steps.

## Reproduce
Python 3.12. From this `lab/` directory, create an isolated environment.
The original experiment environment is recorded in
[`results/environment.txt`](results/environment.txt); its NumPy 2.3.5
and OpenCV 4.12.0.88 versions conflict with OpenCV's published dependency
metadata. The shared [requirements file](../requirements-py312.txt) instead
uses NumPy 2.2.6, which satisfies that metadata. This does not change the
archived results or claim that the original environment was resolver-clean.
See [the reproduction check](../REPRODUCTION.md) for the validation scope.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r ../requirements-py312.txt
pip check
git init ../magsac-reference
git -C ../magsac-reference remote add origin https://github.com/danini/magsac.git
git -C ../magsac-reference config core.sparseCheckout true
printf 'data/homography/\n' > ../magsac-reference/.git/info/sparse-checkout
git -C ../magsac-reference fetch --depth 1 --filter=blob:none origin d259f8b3a8925025e45667241fb68629b07603bb
git -C ../magsac-reference checkout --detach FETCH_HEAD
git -C ../magsac-reference rev-parse HEAD
export HOMOGRAPHY_DATA="$(cd ../magsac-reference/data/homography && pwd)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m unittest test_lab -v
python freeze.py verify --manifest results/protocol.freeze.json
python freeze.py verify --manifest results/final.freeze.json
python extended.py --split test --configs results/final_configs.json --repeats 20 --out reproduced_test.json
```

The archive intentionally excludes upstream data, installed dependencies and any third-party images. You can obtain the public corresponding dataset via the authors' repo. No model weights or labels are given to the chosen candidate; the evaluator reads ground-truth annotations only to score. Repeated seeds are not independent scenes. OpenCV can be deterministic for some calls, and runtime measurements vary with hardware and load.

## Sources
- [MAGSAC++ (CVPR 2020)](https://openaccess.thecvf.com/content_CVPR_2020/papers/Barath_MAGSAC_a_Fast_Reliable_and_Accurate_Robust_Estimator_CVPR_2020_paper.pdf), uses Homogr and EVD.
- [MAGSAC data and implementation](https://github.com/danini/magsac/tree/d259f8b3a8925025e45667241fb68629b07603bb/data/homography).
- [Larger HEB benchmark (CVPR 2023)](https://github.com/danini/homography-benchmark), not evaluated in this run.
- [VSAC (ICCV 2021)](https://openaccess.thecvf.com/content/ICCV2021/papers/Ivashechkin_VSAC_Efficient_and_Accurate_Estimator_for_H_and_F_ICCV_2021_paper.pdf), not independently reproduced.
- OpenCV 4.12.0, DEGENSAC 0.3.1 and PoseLib 2.0.5 installed into an isolated target directory for this run.

`results/` contains exact per-trial figures, candidate revisions, configurations, and the frozen manifest. The public local partition differs from complete published evaluation protocols. Do not compare the local metrics numerically with leaderboard values unless protocols are matched.
