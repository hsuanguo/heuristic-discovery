# Continuous nonlinear least squares on the 55-sample panel

This follow-up adds a conventional variable-projection baseline to the
[noise comparison](run.py). It is a local implementation, evaluated after
inspection of the original study. The primary scan, estimator and archived
counts remain unchanged.

## Method

Minimize the sum of squared complex residuals over two continuous
frequencies and two unrestricted complex amplitudes. This objective
corresponds to maximum likelihood under independent circular Gaussian
errors. It does not model the bounded support of disk noise.

The [solver](nls.cpp) projects the amplitudes out at every step. With
center frequency c and half-gap h in DFT bins, it demodulates by c and
uses the orthogonal columns cos(ht) and sin(ht)/h on centered time
t = 2π(j − 27)/55. Damped projected Gauss–Newton steps refine c and
h squared. The minimum full separation is 0.0002 bin (about 364 Hz)
to avoid coincident columns. The fit uses no true gap, center,
amplitude ratio, phase, noise parameters or DiskQ estimates.

The [driver](nls.py) tries five starts. The first is the archived
forward-backward ESPRIT estimate. The second combines the strongest
FFT peak and the strongest residual peak after a one-tone fit. Both
peaks use eightfold zero padding and parabolic interpolation of power.
Three more starts use a half-bin separation with centers offset by
−0.25, 0 and +0.25 bin from the strongest peak. The smallest final
residual wins. A global minimum is not guaranteed.

## Paired results

The ten seeds, batches, clean signals and two equal-power noise laws
match [the original diagnostic](noise_counts.csv). Each row contains
50,000 paired decisions. Both absolute errors must be strictly below
the stated tolerance. A win means only DiskQ hit, a loss means only
NLS hit. All records remain in the denominator.

| Noise | Tolerance | NLS | DiskQ | Wins | Losses | DiskQ minus NLS, pp | 95% interval, pp |
|---|---:|---:|---:|---:|---:|---:|---:|
| Disk | 100 kHz | 90.572% | 99.056% | 4,317 | 75 | +8.484 | 8.235 to 8.733 |
| Gaussian | 100 kHz | 90.604% | 93.590% | 3,231 | 1,738 | +2.986 | 2.711 to 3.261 |
| Disk | 20 kHz | 61.830% | 60.442% | 5,571 | 6,265 | −1.388 | −1.814 to −0.962 |
| Gaussian | 20 kHz | 62.050% | 50.136% | 3,464 | 9,421 | −11.914 | −12.347 to −11.481 |

Intervals are unadjusted paired normal intervals. Subtract the two hit
indicators on each trial. Use their mean plus or minus 1.96 times the
sample standard deviation of the differences divided by the square root
of 50,000. [Counts by seed](nls_counts.csv) include 885 disk and 889
Gaussian fits at the separation floor. No output was invalid. The
iteration cap was raised from 60 to 300 and then 3,000 after preliminary
runs to reduce truncation. No selected fit reached the final cap.

## Reproduction

Run in this directory after installing the [sample study](README.md)
dependencies. Build products and replay CSVs are local outputs.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
make -j3 all
g++ -O3 -ffp-contract=off -std=c++17 -fPIC -shared nls.cpp -o nls_core.so
python nls.py > replay-nls.csv
diff -u nls_counts.csv replay-nls.csv
python check_nls.py
```

The replay checks all 20 archived block counts for FB-ESPRIT and DiskQ
at both tolerances. The [numerical checks](check_nls.py) fit the complex
amplitudes independently with NumPy on the first 512 records per noise
law. Every checked final residual sum of squares improved on the ESPRIT
start. Agreement with the C++ objective was within 6.3e−12 in absolute
units. Further local refinement with SciPy on the first 128 records per
law reduced the objective by less than 6.4e−11 in relative terms in this
run. These checks cover a subset and do not certify a global minimum.
