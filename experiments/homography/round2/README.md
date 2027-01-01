# Round 2: Hierarchical EIV consensus
Second Heuristic Discovery run, 2026-12-31. Local fixed-correspondence HPatches transfer benchmark. Read CONTRACT.md and REPORT.md. No official SOTA claim.

## Reproduction
The layout preserves sibling `lab/` dependency from round 1. Use a
disposable checkout or copy of `experiments/homography/` because preparation
writes the match manifest. The shared [requirements file](../requirements-py312.txt)
uses NumPy 2.2.6 instead of the historical 2.3.5 to satisfy OpenCV
4.12.0.88's published requirements. See [the reproduction check](../REPRODUCTION.md)
for validation scope. Start from `experiments/homography/`:

```sh
python3.12 -m venv .venv312
. .venv312/bin/activate
pip install -r requirements-py312.txt
pip check
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
cd round2
curl -fL -o hpatches-sequences-release.zip https://huggingface.co/datasets/vbalnt/hpatches/resolve/main/hpatches-sequences-release.zip
printf "%s  %s\n" 99cf7e1ca167896eb4ca2fe3d903beff6566243a3c0c8e07a13a2596648ad670 hpatches-sequences-release.zip | sha256sum -c -
cp results/match_manifest.json original_match_manifest.json
python prepare_hpatches.py
# Compare regenerated manifest and match-file hashes to the archived versions.
cmp original_match_manifest.json results/match_manifest.json && python verify_matches.py
# If either check differs, stop and disclose the difference before evaluating.
python -m unittest test_round2 -v
python ../lab/freeze.py verify --root .. --manifest results/final.freeze.json
python ../lab/freeze.py verify --root . --manifest results/super_repair.freeze.json
python evaluate.py --workers 5 --configs results/final_configs.json --out reproduced.json
```

Stop if either manifest fails, including the separate check for the repaired SupeRANSAC adapter.

The preparation script regenerates the identical predeclared 112-sequence selection and the manifest; byte-for-byte formatting may vary if data or environment differs. Preserve the original archive manifests before rerunning. No original images or extracted correspondences are redistributed.

SupeRANSAC's public wheel requires Python 3.11. In a second isolated environment:

```sh
python3.11 -m venv ../.venv311
. ../.venv311/bin/activate
pip install numpy==2.3.5 pysuperansac==1.0 pillow==13.0.0
python super_run_fixed.py --threshold 5 --workers 3
mv results/super_hpatches.json reproduced_super5.json
python super_run_fixed.py --threshold 3 --workers 3
mv results/super_hpatches.json reproduced_super3.json
```

The original super_run.py was frozen before evaluation; it aborted at a non-conforming .ppm header. The fixed adapter reads image sizes using Pillow, was separately frozen, and both threshold runs were restarted. No changes to candidate, scoring protocol, split, matches or configured thresholds.

## Isolate inputs in new comparisons

The archived evaluator passes the same arrays to each method. For new
experiments, run one config per invocation so an in-place edit cannot
affect the next method. Keep the original evaluator and manifests intact.
For example, after preparing and verifying the data, run the following
from `round2/` in the Python 3.12 environment.

```sh
python - <<'PYTHON'
import json
from pathlib import Path
import subprocess
import sys

configs = json.loads(Path("results/final_configs.json").read_text())
out = Path("runs/isolated")
out.mkdir(parents=True, exist_ok=False)
for i, config in enumerate(configs):
    single = out / f"config-{i}.json"
    single.write_text(json.dumps([config]))
    subprocess.run([sys.executable, "evaluate.py", "--workers", "5", "--configs",
                    str(single), "--out", str(out / f"result-{i}.json")], check=True)
PYTHON
```

Keep all configurations and compare per-pair errors by method, scene and
pair. Report discrepancies and measure timing separately for this protocol.

## Development

To reproduce development search, obtain the round-1 data from https://github.com/danini/magsac at d259f8b3a8925025e45667241fb68629b07603bb into sibling magsac-reference/ or set HOMOGRAPHY_DATA. Execute dev.py using the configs in results/. The previous EVD test is deliberately development now. SupeRANSAC development tuning used inferred image extents and is stored with its log; no actual old-image dimensions were required by other baseline APIs. The final HPatches comparison uses real image dimensions.

Source citations:
- https://github.com/hpatches/hpatches-dataset (official archive and dataset)
- https://openaccess.thecvf.com/content_CVPR_2020/papers/Barath_MAGSAC_a_Fast_Reliable_and_Accurate_Robust_Estimator_CVPR_2020_paper.pdf
- https://arxiv.org/html/2506.04803v1 (SupeRANSAC Table IV — HEB, not comparable to our fixed-SIFT HPatches test)
- https://github.com/danini/superansac
- https://github.com/danini/homography-benchmark (HEB; not evaluated)

For development SupeRANSAC reproduction, after obtaining old data run `python prepare_super_dev.py` in Python 3.12, and `python super_run.py --dev` in the Python 3.11 environment. This uses only old development labels to select threshold, not HPatches. The SupeRANSAC API has no exposed random seed. The report's fixed 3px and 5px threshold settings are in results/super_frozen.json.
