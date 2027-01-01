# Reproduce the IQ experiment

Run from `experiments/iq-magnitude/`. The original source and outputs
from `IQ-Magnitude-Lab.zip` are preserved in `src/` and `results/`.
The [checksums](results/SHA256SUMS) were made at publication time.
The figure and Python domain cross-check are additions.

## Search, proof and error statistics

Use Python 3.10+ with the standard library. The publication check used
Python 3.12.16. No data downloads or random seeds are needed.

```sh
sha256sum -c results/SHA256SUMS
python src/verify.py
python src/check_domain.py
python src/figure.py --check
```

- Compare with [certificate.txt](results/certificate.txt). Expect 153
  qualifying lines, maximum weight 6 and at most 10 of 11 points covered.
  The selected coefficients give a peak of 0.332090182117%.
- The domain check folds the grid using sign and permutation multiplicities,
  including the unpaired magnitude of −2048. It checks the shift/add formula
  against the four projections and compares peak, RMS and signed mean with
  [exhaustive.txt](results/exhaustive.txt) within 1e−9 percentage points.
  This checks arithmetic and distributions. RTL equivalence needs the
  simulation below.
- `python src/figure.py` regenerates [error.svg](figures/error.svg) from
  the coefficient pairs in [verify.py](src/verify.py), sampling every
  half degree and adding line intersections and stationary directions.
  The certificate controls the extrema independently of plotting density.

## Post-hoc coefficient comparison

Run `python src/check_candidate.py` with Python 3.10+ and the standard
library. This standalone follow-up evaluates the frozen and alternative
formulas directly for every ordered pair from −2048 through 2047 on each
axis, skipping only (0, 0). It checks the peak, RMS and signed mean against
the [follow-up table](REPORT.md#post-hoc-pareto-candidate-for-lower-bias)
at the displayed precision. The original checksums and hardware runs cover
the frozen comparison only.

## Exhaustive RTL simulation and synthesis

The publication rerun used Debian x86-64, Python 3.12.16, Verilator 5.054,
Pyosys 0.72, GNU Make and g++ 14.2. In a Python 3.12 environment with
GNU Make and a C++20 compiler, use the commands below. Omit the Verilator
package if the matching system executable is available.

```sh
python -m pip install verilator==5.54.0 pyosys==0.72
mkdir -p runs/iq
cp -R src/. runs/iq/
(cd runs/iq && sh sim.sh && python synth.py)
diff -u results/exhaustive.txt runs/iq/output/exhaustive.txt
diff -u results/xc7.json runs/iq/output/xc7.json
```

The [testbench](src/rtl/exhaustive.cpp) must print PASS for all
16,777,216 pairs across six RTL implementations with zero mismatches.
Compare the numeric errors within the tolerance above if floating-point
printing differs. The [mapping script](src/synth.py) should report zero
DSP48E1 cells for every implementation. Compare the remaining cell counts
to [xc7.json](results/xc7.json) using the original tool version. Record
tool differences alongside any changes. These commands write only to
a disposable copy under `runs/`.
