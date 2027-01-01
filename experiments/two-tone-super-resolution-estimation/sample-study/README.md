# Two-tone super-resolution estimation with a variable sample budget

This supplement covers the 99% resolution study and the follow-up noise test.
All counts come from synthetic complex signals sampled at 100 MHz. For the main
population the true gap is 200 kHz. Each sorted frequency error must be strictly
below 100 kHz. The blind estimator receives the waveform alone. Its design
used the population ranges and development results at this gap.

## Where to find the evidence

| Question | Counts by seed | Summary or derivation |
|---|---|---|
| How many consecutive samples suffice? | [Scan](blind.csv), [53](n53.csv) and [54](n54.csv) | [Joint intervals](joint.csv) and [original scan](rates.csv) |
| What if the receiver knows the weak tone magnitude? | [Calibration](calibration.csv), [paired comparison](pair48.csv) | [Independent trials](cal_rates.csv), [same 48-sample records](pair_rates.csv) |
| What if sampling can continue after 48 points? | [Stopping decisions](adaptive.csv) | [Length distribution and accuracy](adaptive_rates.csv) |
| How does DiskQ compare with multistart least squares? | [Matched blocks](nls_counts.csv) | [Method, paired differences and replay](nls.md) |
| What if the noise is Gaussian? | [Noise comparison](noise_counts.csv) | [Matched counts at 55 points](noise.csv) |
| Could any estimator reach 99% at 38 points? | [37 points](bound/result37.txt), [38 points](bound/result38.txt) | [Derivation and test](bound/proof.md) |
| How sensitive are results to implementation? | [Smaller batches](small.csv) | [Score changes](small_rates.csv), [CPU timings](cost.csv) |

The 23-length scan used 36 through 57 samples and 64 samples. Read the
`verify` rows of [joint.csv](joint.csv) at 53 and 54. Independent follow-ups
resolved 53 below target and left 54 uncertain. The first confirmed length
is 55. The original scan and follow-ups are reported separately. The final
Bonferroni error allocation is 0.020 for the scan, 0.004 for 53, 0.025 for 54
and 0.001 for the two lower-bound tests together. The lower-bound calculation
uses simulated latent variables solely to bound error. The gain-calibrated and
adaptive experiments each have separate confidence statements.

In [rates.csv](rates.csv), numeric cases give gaps in kHz. The fixed-center
case uses 20.0 and 20.2 MHz. The stress case also fixes the amplitude ratio
at 100 and the disk radius at 0.1 times the weak amplitude. A, B and C use
the ten-sample experiment's physical gap ranges with longer records.
`quarter`, `tenth` and `twentieth` specify per-tone tolerances as fractions
of the record's true separation. All rates are fractions.

The noise diagnostic pairs the same 50,000 clean records across two noise
laws. At disk radius $r$ the complex noise power is $r^2/2$. The Gaussian
draw uses standard deviation $r/2$ on each real axis. Columns in
[noise.csv](noise.csv) count hits and end in the tolerance in kHz.
`esprit` denotes local forward-backward LS-ESPRIT on a 28 × 28 Hankel
matrix, `robust` the initial residual fit, `coverage` the previous method and
`diskq` the [new blind estimator](diskq.md). These diagnostic records are
separate from the 550,000-record confirmation at 55 points.

The [post-hoc comparison](nls.md) uses the exact same records and tolerances
to evaluate nonlinear least squares with five starting points. Its
[driver](nls.py) checks both DiskQ and FB-ESPRIT totals in every block.
The [illustration record](first_record.json) is row zero of the first
512-record disk batch with seed 2210030000. Both additions leave the
original estimator, inputs and sample-budget decisions unchanged.

## Study protocols

English translations of the five frozen study protocols:

- [Fixed-length blind scan](plan.en.md)
- [Independent 53-point verification](verify53.en.md)
- [Independent 54-point verification](verify54.en.md)
- [Known-amplitude calibration](calibrated.en.md)
- [Adaptive sample budget](adaptive.en.md)

Each translation links to its byte-preserved original. The translations are
reader aids, not new pre-registrations or replacements for the source locks.

## Check archived results

Run in this directory on Linux with GNU Make, a C++17 compiler and Python
3.10 or later. The recorded environment used Python 3.12.16, NumPy 2.3.5,
SciPy 1.17.0 and G++ 14.2. Run in a copy if you want to keep the current
`joint.csv` untouched. Compiled libraries are built locally.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
make -j3 all calibrated.so
python check_results.py
python run.py > replay-noise.csv
diff -u noise.csv replay-noise.csv
python noise_counts.py > replay-blocks.csv
diff -u noise_counts.csv replay-blocks.csv
```

The checker verifies the original source and plan hashes, recomputes summary
tables from seed blocks, writes joint intervals, and tests gain invariance,
prefix-only decisions, permutations and batch size. The five locked study
plans remain byte-for-byte unchanged; the English translations are not part
of the frozen hashes. Local hashes verify file integrity without establishing
an external registration date. The separate noise
script replays the generator with fixed seeds. The archived block counts
were reconstructed from those seeds and checked against the original totals.

## Run the estimators

Use [the checked interface](../deploy.py) for public inference. Run this
example from `sample-study/` after the build above. It selects the local
archive and imports the shared wrapper from the parent directory.

```sh
PYTHONPATH=.. python - <<'PY'
import numpy as np
from confirm import generate
from deploy import estimate

y, truth, gap = generate(np.random.default_rng(11), 16, 64, "200")
previous_hz = 1e8 * estimate(y[:, :55], "coverage")
fixed_hz = 1e8 * estimate(y[:, :55], "diskq")
calibrated_hz = 1e8 * estimate(y[:, :48], "calibrated")  # weak magnitude known to be 1
frequencies, sample_counts = estimate(y, "adaptive")
adaptive_hz = 1e8 * frequencies
PY
```

See the [numerical limits and CLI](../REPRODUCTION.md#checked-deployment).
These checks are unscored. The historical replay below still uses the
frozen functions directly, including their original normalization.

Each row is one record. The [calibrated method](calibration.md) uses an
additional measurement assumption. The adaptive method reads only prefixes
and can require up to 64 samples. Its stopping experiment measures sample
use in offline replay. CPU timings measure batch throughput.

## Regenerate all data

In a disposable copy, run the build above and then the following commands.
These replace the counts and summary files. The default process count can
be adjusted for the long simulations by setting `WORKERS`. Small changes
in numerical libraries or batch sizes can change individual decisions.

```sh
python study.py > blind.csv
python study.py stats > rates.csv
python verify53.py > n53.csv
python verify53.py stats > n53_result.csv
python verify54.py > n54.csv
python verify54.py stats > n54_result.csv
python calibrated_test.py > calibration.csv
python calibrated_test.py stats > cal_rates.csv
python adaptive.py > adaptive.csv
python adaptive.py stats > adaptive_rates.csv
python pair48.py > pair48.csv
python pair48.py stats > pair_rates.csv
python streaming.py > small.csv
python streaming.py stats > small_rates.csv
python check_results.py
python run.py > noise.csv
python noise_counts.py > noise_counts.csv
python cost.py > cost.csv
cd bound
sha256sum -c locked.sha256
g++ -O3 -march=native -std=c++17 -ffp-contract=off -fno-math-errno polygon.cpp -o polygon
./polygon 37 250000 819271375
./polygon 38 1600000 819271386
g++ -O3 -ffp-contract=off -std=c++17 check.cpp -o check
./check
```

The scan, two follow-ups, calibrated tests and stopping tests use 11,050,000
records across 2,210 distinct seed blocks. The paired and small-batch audits
reuse records. The noise diagnostic and lower-bound simulations have separate
seeds. The generator, parameters and batch sizes let readers reconstruct the
signals without storing the full IQ arrays.
