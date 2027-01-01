# Two-tone super-resolution estimation with ten samples

This is the ten-sample study from `Two-Tone-Benchmark-Lab.zip` (the `he/`
experiment). It independently reconstructs six slices of Figures 2f–g and
6f–g in X. He, P. Liu and J. Wang,
[Two-Point Resolution in Spectral Super-Resolution](https://arxiv.org/html/2605.04601v1).
The IQ samples, implementations and threshold summaries are ours. The paper
does not specify every generator, discretization and solver choice.

## How to read the results

| Question | Source |
|---|---|
| Which of the 113 settings passed? | [Per-method counts and IQ hashes](out/main.csv) |
| What gap was sufficient on this grid? | [Transitions](out/transitions.csv), first six rows |
| Did zero misses persist on fresh draws? | [Retests](out/retest.csv) from [locked gaps](out/repeat.csv) and [nearby gaps](out/near.csv) |
| Does the result survive amplitude mismatch? | [Exploration](out/holdout.csv), [ablation](out/ablation.csv), [fresh comparison](out/confirm.csv) |
| Does the grid or noise model matter? | [Fine grid](out/fine.csv), [extreme ratios](out/extreme.csv), [noise near the disk rim](out/rim.csv) |

Each cell uses 10,000 paired records. Both sorted absolute errors must
be strictly below half the true gap. Unresolved records fail. A cell
passes only with zero misses. The transition is the first tested gap
after the last failure in a slice. Negative relative changes favor our
**SoftBox**. The statistic depends on the tested grid and random draws.
Gaps within a slice share nuisance draws. The 113 cells are dependent.

We use ten equally spaced nodes including both endpoints of $[-1,1]$.
Locations lie in $(-\pi/2,\pi/2)$, with one DFT bin equal to $0.9\pi$
in location units. The feasible midpoint, common phase and orientation
are uniform. The weak amplitude is one and the main amplitude ratio is
three. Each noise draw is uniform by area in a complex disk of radius
$\sigma$. The fixed phase is measured at the midpoint of the record.

**UE** is real unitary ESPRIT with a 6 × 5 Hankel matrix. **ML** is our
grid least-squares baseline. It and SoftBox use all 51,360 distinct
pairs of 321 locations on the same support. ML takes the smallest
residual. SoftBox averages the positions with residual and fitted
power weights. Both know the support. UE uses the sampling times and
model order. No method receives the true gap, phase, amplitude ratio
or noise radius. The separate `Soft` column uses a one-bin gap cap.
`NoBalance` is a post hoc diagnostic, tested again on fresh seeds.

SoftBox cleared 89 cells, ML 74 and UE 69. At 0° the SoftBox transition
was 16–20% lower than the better reconstructed baseline. At 72° it tied.
Fresh batches had misses at four of the six original SoftBox thresholds.
At 72°, $\sigma=0.01$ and gap 0.28, raising the amplitude ratio from 3
to 100 changed SoftBox from zero misses to 30,000 in 30,000. UE had zero
at both ratios. These results support a comparison within this protocol.

## Reproduction

Run `python check_results.py` in this directory to check paired counts,
thresholds and retests using the standard library. The archived CSVs
retain seeds and counts. A full replay regenerates the binary IQ
examples and per-record decisions locally. Run it in a disposable copy,
since the scripts overwrite the CSVs. The original environment used
Linux x86-64, GCC 14.2, GNU Make, Python 3.12 and NumPy 2.3.5. Numerical
libraries and CPU instructions can affect borderline decisions.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
make grid.so ablate.so
python experiment.py
python repeat.py
python near.py
python robustness.py
python diagnostic.py
python confirm.py
python validate.py
python summarize.py
python collect.py
python audit.py
python check_results.py
```

For a quick numerical check after building, run
`python -c 'from validate import validate; validate()'`. This compares
the C++ grid calculations with an independent NumPy implementation.
