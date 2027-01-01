# Reproduce the two-tone super-resolution estimation experiments

Run from `experiments/two-tone-super-resolution-estimation/` on Linux. The [sample-budget study](sample-study/README.md) includes separate build, replay and bound checks for the 99% question. The steps below cover the ten-sample mixture.

## Ten-sample archive

The original
`Two-Tone-84-Lab.zip` supplies the estimator and bound sources, frozen
plans and CSV results. The CSV files in `results/` use LF line endings.
The chart, aggregate audit and English account were added for publication.
The auxiliary bound source is isolated from estimation. Neither run needs a GPU,
training or externally hosted data.

## Quick audit

Use Python 3.10+ with the standard library.

```sh
python src/audit_results.py
python src/audit_samples.py
python paper-comparison/check_results.py
python src/figure.py --check
```

The [audit](src/audit_results.py) verifies all three original source locks,
recomputes the 28 score rows and simultaneous lower limits from
[counts](results/counts.csv), recomputes the 112 paired contrasts and their
intervals from [discordant counts](results/pair_counts.csv), and checks the conversion from the joint
score limit to the conditional limit on A. It cannot validate predictions
or derive the bound from counts alone. Run `python src/figure.py` to rebuild
[the chart](figures/hit-rates.svg) from [scores](results/scores.csv).

## Checked deployment

Use [deploy.py](deploy.py) for new IQ inputs. The archived [Primary](src/est/analytic.py),
[Coverage](sample-study/proposed.py) and [DiskQ](sample-study/diskq.py)
functions are the original research implementations. They assume numerically
suitable data and remain unchanged for replay. The wrapper has no score.
The English report and PDF describe the scored methods. The original plans
and source code are historical records; [English protocol translations](sample-study/README.md#study-protocols)
link to the frozen originals without changing their hashes.

### Build and test on Linux

The replay environment used Debian 13 x86-64, GCC 14.2, GNU Make and
Python 3.12.16. Use Python 3.10+ with compatible NumPy and SciPy builds.
The archived makefiles use native optimization and x86-specific options.

```sh
python -m pip install numpy==2.3.5 scipy==1.17.0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
make -C src/est -j2 profile.so disk.so
make -C sample-study -j3 all calibrated.so
python -m unittest -v test_deploy
```

The [integration tests](test_deploy.py) exercise actual compiled entry
points, compare outputs with direct archive calls, and check rejection,
endpoint behavior and prefix-only stopping. They are separate from the
repository's standard-library tests.

### Select one method per call

Supply a complex NumPy array in a `.npy` file. The CLI prints JSON.
Errors go to stderr with a nonzero exit code and no estimates on stdout.

| Command | Input shape | Output |
|---|---|---|
| `python deploy.py primary ten.npy` | `(10,)` or `(B, 10)` | One pair or B pairs in paper coordinates |
| `python deploy.py coverage records.npy` | `(B, N)` | B pairs in cycles/sample, previous rule |
| `python deploy.py diskq records.npy` | `(B, N)` | B pairs in cycles/sample, current blind rule |
| `python deploy.py calibrated records.npy` | `(B, N)` | B pairs in cycles/sample, unit weak magnitude required |
| `python deploy.py adaptive full.npy` | `(B, 64)` | Frequencies in cycles/sample and lengths used |

B must be positive and N at least eight. Multiply cycles/sample by the
sample rate to get Hz. For Primary, divide the position difference by
$9\pi$ to obtain the gap in cycles/sample. The shape checks do not
extend any statistical claim to new lengths or distributions.

- Each row must contain finite complex samples and a nonzero component.
  Before conversion to complex128, check the largest absolute real or
  imaginary component of each row. The inclusive blind range is
  `[2**-450, 2**450]`. This leaves room for squaring and summing without
  the whole norm underflowing or overflowing. A normal row cannot mask
  an unsafe neighbor. No row is rescaled, clipped, dropped or replaced.
- The calibrated fit uses absolute amplitude and an 18th-power residual.
  Its conservative numerical range is `[2**-32, 2**32]`. The receiver
  still needs to know that the weak magnitude is one.
- Adaptive replay validates only the prefixes of records still active at
  each checkpoint. Unused suffixes cannot influence an earlier decision.
- A range check addresses numerical scale. It cannot diagnose every
  ill-conditioned fit or guarantee the presence of two tones.

### Python example

For Python imports, select the archive using `PYTHONPATH` in a fresh process.
Both frozen archives contain a module named `adaptive`. The CLI sets the
archive path automatically.

```sh
PYTHONPATH=src/est python - <<'PY'
from deploy import estimate
import numpy as np
t = np.linspace(-1., 1., 10)
y = np.exp(-.16j*t) + 3*np.exp(1j*(.24*t+.2))
x = estimate(y, "primary")
assert x.shape == (2,) and np.isfinite(x).all() and x[0] <= x[1]
np.testing.assert_array_equal(x, estimate(8*y, "primary"))
np.save("ten.npy", y)
print(x)
PY
python deploy.py primary ten.npy
```

For the other methods, use `PYTHONPATH=sample-study` from this directory.
The [sample guide](sample-study/README.md#run-the-estimators) shows a complete
example. The [weights](src/est/weights.txt) and [vote coefficients](src/est/vote.txt)
are only needed for archived comparisons.

## Full estimator comparison

Allow several CPU minutes for each study. Use a fresh copy to keep generated data separate. Seeds are `862350000 + 1000*k + j` for A, B, D and
direct C in that order, with zero-based indices and 21, 23, 12 and 8
batches of 5,000. The generator and methods are in [lab.py](src/est/lab.py).

```sh
mkdir -p runs/replay
cp -R src/est src/check runs/replay/
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export WORKERS=7 FINE_WORKERS=4
(
  cd runs/replay/est
  make -j4
  python lab.py
  python score.py
  python verify.py
)
python src/pair_counts.py runs/replay/est/out > runs/replay/pair_counts.csv
diff -u results/pair_counts.csv runs/replay/pair_counts.csv
```

Expect 320,000 inputs, 64 distinct waveform hashes and 2,048 audited
predictions per method. For `Primary` at tolerance 0.5, expect A/B/D hit
counts of 107,201 / 43,455 / 14,206 and stratified C of 0.6104293082.
The [pair exporter](src/pair_counts.py) was added for publication. Wins
mean that only Primary hit and losses mean that only the comparator hit.
See [paired comparisons](results/paired.csv) and [slices](results/slices.csv).

## Optional numerical upper-limit study

[Stage one](src/check/bound.py) uses seeds `691200000 + 100000*k + j`
in 273, 81 and 46 batches of 100. The [extension](src/check/fine_run.py)
uses `739050000 + 10000*k + j` in 96, 40 and 24 batches of 25.
These programs use latent truth and run separately from prediction.

```sh
(
  cd runs/replay/check
  mkdir -p out
  make -j2
  ./test
  python bound.py
  python summarize.py
  python fine_run.py
  python combined.py
  python verify.py
  python audit_cv.py
  python audit.py
  python nested_test.py
  python full_test.py
)
python src/audit_results.py --replay runs/replay
(cd runs/replay && sha256sum -c ../../results/archives.sha256)
```

Expect 10,000 randomized rectangle checks, a first-stage upper limit
of 0.6983252270 and a joint upper limit of 0.6969240817. See
[stage one](results/bound.csv), [joint limits](results/summary.csv),
[relabeling](results/relabel.csv) and [small](results/shift.csv) and
[full-size](results/shift_full.csv) changes of origin.

The replay audit compares six regenerated tables after newline normalization.
The [archive hashes](results/archives.sha256) identify the six original NPZ
files, which are regenerated locally to keep the repository small. The
estimator archives include per-record losses and true positions. The two
bound archives contain the simulated statistics. Compiler flags, hardware,
random libraries or compression can affect byte identity. Report discrepancies
and inspect the underlying arrays before attributing any difference to a
method. An internal replay does not establish third-party reproduction.

## First-page comparisons and example

Table 1 uses the [multistart least-squares replay](sample-study/nls.md).
The additional solver fits the two complex amplitudes by projection.
The driver reuses the 20 archived noise blocks, verifies the original
FB-ESPRIT and DiskQ counts and records the paired outcomes for NLS.
Run the commands in that note for a complete replay of the comparison.

The [example renderer](src/plot_resolution.py) computes the Fourier
magnitude directly from the [stored 55 samples](sample-study/first_record.json).
The frequency estimates come from DiskQ on the original first batch.
From the experiment directory, after building the sample-study libraries,
run `PYTHONPATH=sample-study python src/plot_resolution.py --replay`
to regenerate the observations and verify the two estimates. The
illustration uses the first record by position, without filtering by success.

## Additional panels

- For the fixed sample budget, selective stopping, calibration and equal-power noise comparison, follow the [sample study guide](sample-study/README.md). The [light audit](src/audit_samples.py) uses archived counts. The separate build and simulation commands test numerical implementations and recompute the intervals.
- The [paper comparison guide](paper-comparison/README.md) describes the earlier SoftBox tests on selected literature conditions. Keep the six zero-miss boundaries separate from the mixture averages.
- Run `python src/figure.py` for all three charts. The [sample-count renderer](src/plot_budget.py) uses the adjusted intervals from [joint.csv](sample-study/joint.csv). The 53- and 54-sample close-up uses independent follow-ups. The 55-sample interval comes from the scan.
