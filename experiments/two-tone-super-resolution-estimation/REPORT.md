# Two-Tone Super-Resolution Estimation

*Resolving two tones 0.11 DFT bin apart from 55 complex samples*

**Evidence level** — Evaluated

[English PDF](Two-Tone-Super-Resolution-Estimation.pdf) · [Data and evaluation contracts](CONTRACT.md) · [Reproduction guide](REPRODUCTION.md)

## Abstract

We propose **DiskQ**, a two-tone super-resolution estimator that resolved
**99.0896%** of simulated pairs separated by **0.11 Fourier bin**.
With 55 complex samples at 100 MHz, one discrete Fourier transform (DFT)
bin spans 1.818 MHz. The tones are only 200 kHz apart. DiskQ knows the
number of tones but receives no true frequencies or separation.
It integrates over plausible signals under a bounded-noise model and
selects the frequency pair with the greatest weighted chance of resolving
both tones together.

A hit requires **both absolute errors below 100 kHz**. In 550,000 records
with noise uniform in a complex disk, DiskQ resolved 544,993 pairs
(adjusted interval 99.0462–99.1317%). The shortest length confirmed
to reach 99% was 55 samples. At 54 samples, five million additional
trials left the result unresolved.

On 50,000 separate disk-noise records, DiskQ led multistart nonlinear
least squares (NLS) by **8.484 percentage points** and forward-backward
ESPRIT (FB-ESPRIT) by **10.716 points**. This advantage in resolving
both tones did not extend to finer frequency estimation. At a 20 kHz
tolerance, NLS led under both disk and Gaussian noise.

**Table 1. DiskQ versus established estimators on the same 55-sample records.**
The last column measures our gain in percentage points (pp) over NLS,
the stronger of the two reference implementations in all four comparisons.

| Noise | Both errors below | FB-ESPRIT | Multistart NLS | **DiskQ (ours)** | DiskQ − NLS |
|---|---:|---:|---:|---:|---:|
| Disk | 100 kHz | 88.340% | 90.572% | **99.056%** | **+8.484 pp** |
| Gaussian | 100 kHz | 88.254% | 90.604% | **93.590%** | **+2.986 pp** |
| Disk | 20 kHz | 59.864% | 61.830% | **60.442%** | **−1.388 pp** |
| Gaussian | 20 kHz | 59.742% | 62.050% | **50.136%** | **−11.914 pp** |

*Evidence.* [Paired counts by seed](sample-study/nls_counts.csv) · [Solver and checks](sample-study/nls.md).
Both baselines are local implementations. Only DiskQ uses the signal
and noise distribution priors. Each noise law uses the same
50,000 clean signals and matched conditional noise power. The 550,000-record
confirmation above uses different signals. **A public SOTA ranking remains open.**

![A single broad Fourier peak contains two true tones 0.11 bin apart. On this first paired disk record, DiskQ estimates the two frequencies within 5 kHz.](figures/resolution.svg)

*Example.* This is the [first disk-noise record](sample-study/first_record.json)
from the comparison in Table 1. The curve shows the normalized Fourier magnitude of the 55 samples
evaluated on a fine grid. The dots show native DFT samples and the green lines
mark the two true tones. The errors of +3.50 and −4.77 kHz describe this record alone.

## Problem

### What super-resolution means here

The 55 samples span 0.54 microseconds from the first observation to the last.
At this sampling rate, a DFT would need 500 samples for its **bin spacing**
to equal the 200 kHz gap. This ratio describes the frequency scale. It does
not imply a ninefold sample saving over another estimator. Interpolating a
Fourier spectrum can draw a smoother curve without separating its peaks,
as the example above illustrates.

### Signal model and resolution criterion

Given a known model order of two, observe one record

```math
y_j=\sum_{k=1}^{2}a_k\exp(2\pi i f_k j/F_s)+n_j,\qquad j=0,\ldots,N-1.
```

Let $\Delta f=f_2-f_1>0$. After sorting the output, define the hit indicator

```math
H_\tau = \mathbf{1}[\max_{k=1,2} |\hat{f}_k-f_k| < \tau], \qquad \tau = \Delta f/2.
```

Here the indicator equals one when the bracketed condition holds and zero
otherwise. The principal statistic is the average of $H_\tau$ over random records.
A missing or invalid pair counts as a miss. Neither model-order detection
nor amplitude recovery enters the score. A 99% hit rate permits both
errors to approach the tolerance. We also measure narrower tolerances.

One DFT bin spans $F_s/N$. We hold the physical gap fixed as the observation
length changes. Ten samples enter a **separate**
experiment to match the short aperture used by He et al. [1].

### Research questions

1. How few consecutive samples suffice for 99% average resolution with unknown absolute gain?
2. How much can an adaptive record length or a known weak-tone magnitude change that result?
3. How do the proposed rules compare with classical controls under the same inputs, including the short-record protocol in the literature?

## Related Work

**What can be compared with published work?** He, Liu and Wang [1] use
ten Fourier measurements and the same per-record half-gap criterion.
For the two reference algorithms studied here, each fixed separation and
noise setting must yield 10,000 successes in 10,000 trials. Their CVX
experiment uses 1,000 trials. We reconstructed selected conditions in
Figures 2 and 6 using local unitary ESPRIT (UE) and exhaustive grid search
(GridML). Table 4 reports all six selected slices. The authors' waveforms,
seeds and exact implementation choices were unavailable.

Dondapati, Nitsure and Mulleti [2] evaluate learned extrapolation followed
by ESPRIT. Their two-tone experiment includes 50 measured samples extended
by 100 predictions, unit magnitudes and normalized mean-square error.
It supplies no interchangeable 99% hit-rate figure for our population.
We did not rerun that model.

| Evidence | Quantity compared | Status |
|---|---|---|
| Selected slices from [1] | First tested gap after the last failure in a slice (local summary) | Local reconstruction with **our earlier SoftBox** |
| Short random-gap mixture | Mean hit rate of **our Primary** and 13 controls | Same simulated records, different prior use |
| Fixed 200 kHz gap | Minimum confirmed length for **our DiskQ** | Local simulation and a model-specific statistical bound |
| Public SOTA at this fixed gap and noise law | Best independently established sample count | No matched result identified in the papers reviewed |

### Established estimators in the 55-sample test

[FB-ESPRIT](sample-study/run.py) estimates the frequencies from the shift
between two overlapping parts of a signal subspace [3]. For a second
comparison we fitted two continuous frequencies by [multistart nonlinear
least squares](sample-study/nls.md). Variable projection [4] solves for
both complex amplitudes at each trial pair. Of five initializations based
on FB-ESPRIT and Fourier peaks, we retain the fit with the smallest residual.
This criterion corresponds to deterministic maximum likelihood in white
Gaussian noise. The search supplies no global optimality guarantee.

All three methods use one waveform, know the order is two and receive
no true gap, center, phases, amplitudes or noise level. DiskQ exploits the
bounded-noise model and population ranges during design. The baselines
do not encode those priors. We added NLS after the original experiment and
replayed the same records without changing DiskQ. This comparison measures
performance on this population. It does not determine the fewest samples
that NLS or FB-ESPRIT would need.

## Method

### A decision that optimizes joint resolution

For a candidate center $c$ and gap $d$ in common frequency units, the
true pair is $(c-d/2,c+d/2)$. The set of predictions scoring a hit is
the rectangle $(c-d,c)\times(c,c+d)$. For candidate weights $w_i$ and
rectangles $R_i$, we choose a pair approximately maximizing

```math
\hat{\mathbf{f}} = \arg\max_{\mathbf{z}} \sum_i w_i \mathbf{1}[\mathbf{z} \in R_i].
```

A residual minimum finds a single fit. Rectangle coverage can favor a
prediction that resolves many plausible pairs. We use finite grids and
numerical integration. The weights are approximate and the estimators
have no proven optimality.

### DiskQ, our proposed estimator for bounded noise

The [initial fit](sample-study/fit.cpp) estimates a carrier and local
derivatives. [Coverage](sample-study/arc.cpp) refines the center and
squared half-gap and searches a 39 × 39 prediction grid. [DiskQ](sample-study/diskq.py)
adds a refinement when the estimated center uncertainty divided by the
estimated gap reaches 0.14, or when the earlier grid has no support.

For such records, [the kernel](sample-study/mc.cpp) explores the two
frequency parameters and two complex amplitudes using 2,048 fixed
scrambled Sobol points. Let $w$ be the weaker fitted magnitude and
$L=\max(0.002w,\max_j|r_j|)$ for residuals $r_j$. Candidates exceeding
the disk cap $0.1w$ are excluded. Retained candidates receive a tempered
factor $L^{-2N\cdot0.85}$ with proposal and amplitude corrections. If the
refinement fails, the earlier estimate stands. The [method note](sample-study/diskq.md)
describes the heuristic approximations. The estimator receives no true
gap, center, phase, amplitude or noise radius. Development used the
200 kHz setting and the population ranges.

### Primary, our separate ten-sample estimator

[Primary](src/est/analytic.py) integrates the unknown disk radius
analytically. Conditional on candidate amplitudes and frequencies, the
log-uniform radius law yields, up to common factors, for $U=0.1w$,

```math
\mathcal{L} \propto \mathbf{1}[L < U] \frac{L^{-20}-U^{-20}}{20}.
```

The [kernel](src/est/disk.cpp) uses 65,536 deterministic quadrature
points per waveform over uncertain complex amplitudes and a warped
49 × 49 coverage grid. Its relative densities per unit log gap in
A, B and D are 9, 8 and 4. It falls back to continuous search if no
usable weight remains. [The derivation](src/est/algorithm.md) specifies
the gain convention. There are no fitted weight files for this rule.
Both Primary and DiskQ require numerical work. The different quadrature
budgets belong to different estimators and tasks.

### Alternative observation conditions

The [calibrated rule](sample-study/calibration.md) knows the weaker
**received** magnitude. It solves for two possible signs of the gap from
derivatives, refits each branch and compares their weighted support.
Knowing the receiver gain alone does not supply this magnitude.
The [adaptive rule](sample-study/adaptive.py) checks prefixes at
24, 32, 40, 48, 56 and 64 samples. It stops early when support, agreement
and uncertainty checks pass. Unresolved records use DiskQ at 64 samples.

## Experimental Setup

All waveforms are synthetic. Unless stated otherwise, the weaker
magnitude is one before normalization. The stronger side is equally
likely to be left or right, the magnitude ratio is log-uniform on
$[1,115]$, and the two phases are independent and uniform. Each record
has a noise radius $s$ drawn log-uniformly from $[0.002,0.1]$ relative
to the weak magnitude. Conditional on $s$, complex errors are independent
and uniform by area in the disk of radius $s$. Each blind estimator
operates on a single record. Methods within a comparison see the same
waveforms, with the prior differences described below.

**Fixed separation.** The [generator](sample-study/bench.py) samples a
center uniformly over a band of width $F_s/9-\Delta f$ centered at
20.1 MHz. We keep $\Delta f=200$ kHz and $F_s=100$ MHz. The [scan](sample-study/plan.en.md)
covered 36 through 57 samples plus 64. We used fresh trials at
[54](sample-study/verify54.en.md) and [53](sample-study/verify53.en.md) after
the scan left them unresolved. We report those follow-ups separately,
without pooling the initial data.

**Inference.** After the initial scan, the follow-up plans reduced its
error budget from 0.050 to 0.024 and then to 0.020. The final allocation
is 0.020 across the 23 scan
lengths, 0.004 at 53, 0.025 at 54 and 0.001 for two necessary-bound
tests. Bonferroni adjustment and two-sided Clopper–Pearson intervals
give at least 95% joint coverage for this family, subject to the
simulation assumptions. The lower endpoint must reach 99% for a pass.
Calibration and adaptive stopping have separate confidence statements.
The noise comparison is descriptive.

**Ten-sample coordinates.** The short-record generator uses $t_j=(2j-9)/9$
and positions $c\pm d/2$ in $[-\pi/2,\pi/2]$ in the exponent $e^{it_j(c\pm d/2)}$.
The adjacent phase increment gives $\Delta f/F_s=d/(9\pi)$.
One ten-point DFT bin therefore equals $0.9\pi$ position units.
The center is uniform conditional on both positions fitting the band.
The [mixture experiment](src/est/plan.md) varies $d$ log-uniformly in
each range. The [paper comparison](paper-comparison/README.md) fixes
phase difference, ratio, gap and radius within each cell.

## Results

### 1. Comparison with established estimators

At the 100 kHz tolerance under disk noise, DiskQ resolved **4,317 pairs
that NLS missed**. NLS resolved 75 that DiskQ missed. The net gain was
4,242 of 50,000, or **8.484 pp** (paired 95% interval 8.235–8.733 pp).
The gain over FB-ESPRIT was 10.716 pp. With Gaussian noise the gain over
NLS fell to 2.986 pp (2.711–3.261 pp).

At the 20 kHz tolerance the signs reverse. DiskQ trailed NLS by
1.388 pp under disk noise and 11.914 pp under Gaussian noise. The
[paired differences](sample-study/nls.md) use unadjusted normal 95%
intervals computed from the within-record hit differences.
The largest advantage is in resolving **both** tones within half their
separation under the noise model used to design DiskQ.

### 2. Fixed sample budget

**Table 2. Both errors below 100 kHz, bounded disk noise.** Previous
and proposed estimates in each row share the same records. Intervals
apply to DiskQ. See [all lengths](sample-study/joint.csv).

| Samples | DiskQ hits / trials | Our earlier Coverage | **Our DiskQ** | Adjusted interval (%) | 99% decision |
|---:|---:|---:|---:|---:|---|
| 48 | 294,759 / 300,000 | 97.9077% | **98.2530%** | 98.1719–98.3316 | Below |
| 53, fresh | 692,525 / 700,000 | 98.6844% | **98.9321%** | 98.8963–98.9672 | Below |
| 54, fresh | 4,950,430 / 5,000,000 | 98.7734% | **99.0086%** | 98.9986–99.0185 | Unresolved |
| **55** | **544,993 / 550,000** | 98.8953% | **99.0896%** | **99.0462–99.1317** | **Pass** |
| 64 | 79,692 / 80,000 | 99.4950% | **99.6150%** | 99.5365–99.6838 | Pass |

![Initial scan and adjusted confidence intervals for 53, 54 and 55 consecutive samples.](figures/sample-counts.svg)

*Figure 1. The bottom panel uses independent follow-ups at 53 and 54.
At 54 the adjusted lower endpoint is 0.0014 pp below the goal.*

**How far is 55 from optimal?** To bound the minimum, we gave a
hypothetical observer extra information, including the actual separation.
Different latent phases and carriers can still produce the same admissible
data. Feasible polygon areas give a lower bound on conditional error.
The [derivation](sample-study/bound/proof.md) supplies a nonnegative
importance-weighted variable $X$ whose expectation bounds every estimator's
failure probability from below.

Under $E[X]\le 0.01002$, the expected product of independent factors
$1+0.30(X_i-0.01002)$ is at most one. At 38 samples, the
[log product](sample-study/bound/result38.txt) was 61.881 on 1,600,000 draws,
exceeding the prespecified cutoff $\log(2000)=7.601$. This supports a
success ceiling of 98.998% at 38. A shorter record could be extracted
from a 38-sample prefix, so the same exclusion covers shorter lengths.
Together with Table 2, this gives **$39\le N^\star\le55$** at the stated
joint confidence. We have neither an estimator attaining 99% at 39
nor a proof that 55 is the minimum.

### 3. Calibrated and adaptive acquisition

**Table 3. Different information and stopping rules.** These are distinct
experiments with separate uncertainty statements.

| Our method | Information and sample budget | Trials | Joint hits (%) | Inference |
|---|---|---:|---:|---|
| DiskQ | Unknown gain, fixed 48 | 300,000 | 98.2530 | Below target |
| Calibrated | Exact weak magnitude, fixed 48 | 1,000,000 | **99.0885** | 95% interval 99.0697–99.1070% |
| Adaptive | Unknown gain, mean 43.0301, maximum 64 | 250,000 | **99.3004** | Joint lower limit 99.2669%, mean length upper limit 43.139 |

The [adaptive panel](sample-study/adaptive_rates.csv) applied DiskQ to
the first 48 samples of the same 250,000 records as a control (98.2400%).
The adaptive policy exceeded fixed-48 DiskQ by 1.0604 pp. **29.2928%** of records used
more than 48 samples. The one-sided exact success limit and Hoeffding
mean-length limit share a 5% error budget. At a 20 kHz tolerance,
the adaptive hit rate fell to 38.0816%. Its result at a 150 kHz gap
was 98.230% using the half-gap criterion.

[Calibration](sample-study/cal_rates.csv) also has a cost. Scaling the
received waveform by 0.9 or 1.1 while retaining the nominal weak magnitude
gave 98.900% and 98.956%, respectively (25,000 records per condition).
On [300,000 shared 48-sample records](sample-study/pair_rates.csv), the
calibrated and blind methods achieved 90.078% and 53.941% at 20 kHz.
The gain assumption therefore matters even more for precision.

### 4. Comparison with the literature under reconstructed conditions

**Table 4. Earlier SoftBox against local implementations of methods from [1].** Entries are the smallest tested gap $d$ with zero misses at that gap
and every larger tested gap in the slice. **Smaller is better.**
The final column measures misses on 30,000 new trials at our initial
threshold. It tests the stability of that threshold.

| Relative phase | Disk radius | UE | GridML | **Our SoftBox** | Reduction vs better control | Fresh misses |
|---|---:|---:|---:|---:|---:|---:|
| 0° | 0.010 | 0.80 | 0.75 | **0.60** | 20.00% | 1 |
| 0° | 0.050 | 1.30 | 1.25 | **1.05** | 16.00% | 1 |
| 0° | 0.100 | 1.75 | 1.60 | **1.30** | 18.75% | 3 |
| 72° | 0.002 | 0.12 | 0.12 | **0.12** | Tie | 0 |
| 72° | 0.006 | 0.22 | 0.20 | **0.20** | Tie | 2 |
| 72° | 0.010 | 0.26 | 0.28 | **0.26** | Tie | 0 |

[First scan](paper-comparison/out/main.csv) · [Thresholds](paper-comparison/out/transitions.csv) · [Fresh draws](paper-comparison/out/retest.csv)

The amplitude ratio was three. The gap steps were 0.05 for 0° and 0.02
for 72°. Each cell contained 10,000 trials. Of 113 dependent cells, 89
passed for SoftBox, 74 for GridML and 69 for UE. GridML and SoftBox
used the same 321 candidate positions and 51,360 distinct pairs. GridML
minimized residual energy. SoftBox averaged pairs with weights depending
on residuals and fitted powers. The comparison excludes the separately
archived one-bin-capped `Soft` variant.

The apparent **16–20% reduction** at 0° describes the first scan.
Four of six boundaries failed the zero-miss criterion on new draws.
Changing the amplitude ratio to ten at 72°, $d=0.28$ and radius 0.010
left [SoftBox with 11,883 hits in 30,000](paper-comparison/out/confirm.csv)
(39.61%) against 30,000 for UE and 29,999 for GridML. The gain is
condition-specific. Table 4 supplies no score for Primary or DiskQ.

### 5. Ten samples with random gaps

We tested 14 rules on 64 batches of 5,000. The [scorer](src/est/score.py)
assigned the 40,000 direct broad-range draws to their true strata only
after prediction. The resulting counts were 129,277 for A, 122,229 for
B and 68,494 for D. The broad-population estimate uses the log widths

```math
C=\frac{A\log 22+B\log 2.5+D\log 3}{\log 165}.
```

**Table 5. Prespecified goals for the same Primary rule.** A is the
wider-gap range, B the narrow range, and C the full distribution, including
the smallest stratum D with $0.01\le d<0.03$. The 84/35/61 goals
are internal. Confidence limits are simultaneous one-sided approximate
95% bounds using Bonferroni-adjusted Wilson limits for A and B and a
stratified normal approximation for C.

| Gap population | Goal | **Our Primary** | Gap to goal | Lower limit | Decision |
|---|---:|---:|---:|---:|---|
| A · 0.075–1.65 | 84% | **82.923%** | −1.077 pp | 82.700% | Estimate below goal |
| B · 0.030–0.075 | 35% | **35.552%** | +0.552 pp | 35.261% | Passed |
| C · 0.010–1.65 | 61% | **61.043%** | +0.043 pp | 60.882% | Unconfirmed |

![Measured classical controls and our ten-sample methods across three gap populations.](figures/hit-rates.svg)

*Figure 2. Joint resolution in percent, higher is better. Each column
has its own scale. The dashed lines mark the internal targets.*

**Table 6. Selected results for [9 of 14 rules](results/scores.csv) on the same 320,000 records.**

| Implementation | Origin | A · Wider | B · Narrow | C · All |
|---|---|---:|---:|---:|
| [UE](src/est/estimators.py) | Classical, local | 70.219% | 6.432% | 43.778% |
| [GridML](src/est/multi.cpp) | Classical, local | 71.081% | 12.511% | 46.472% |
| [CML](src/est/profile.cpp) | Continuous least squares, local | 72.279% | 7.287% | 45.212% |
| Vote | Our earlier fitted rule | 85.001% | 6.119% | 52.556% |
| Analytic | Our earlier numerical integral | 82.426% | 35.851% | 61.139% |
| Adaptive | Our earlier ten-point integral | 82.659% | 36.268% | 60.858% |
| Original | Our 3:2:1 ablation | 84.018% | 31.674% | 60.746% |
| EqualAB | Our alternative weights | 82.308% | 37.563% | 61.121% |
| **Primary** | **Our prespecified rule** | **82.923%** | **35.552%** | **61.043%** |

On C, the paired gain over GridML was **14.571 pp** (unadjusted
95% interval 14.412–14.729 pp). GridML was the strongest classical
control on C. Primary used more distributional information. The ML labels
denote least-squares searches and imply no exact disk-noise likelihood.
The best observed scores on A, B and C belonged to three different
[methods](results/scores.csv). No tested rule passed all three targets.

Direct C alone yielded 61.255% and overlaps the weighted estimate.
At $d/4$, Primary scored 59.111%, 17.035% and 40.882% on A, B and C.
The [counts](results/counts.csv) retain 77 Primary fallbacks and count
12,797 invalid UE outputs as misses. The fallback column tracks Primary
on every row.

**Can all three targets hold?** The [separate feasibility analysis](src/check/theorem.md)
bounds a weighted combination of A, B and C with weights proportional to
$2.025\log 22$, $1.425\log 2.5$ and $0.975\log 165$.
Joint success requires at least 0.697709. An observer with additional
latent information optimized coverage among remaining hypotheses.
After 40,000 draws yielded an inconclusive upper limit of 0.698325,
a [follow-up](src/check/fine/product.md) used 4,000 fresh draws to
estimate the loss when revealing less information. The
[combined one-sided 95% upper limit](results/summary.csv) was 0.696924.
Conditional on B ≥35% and C ≥61%, this implies **A ≤83.843%**
(83.866% with an alternative error allocation). This numerical statistical
bound depends on the model and implementation. It supplies neither a
constructive estimator nor a deterministic impossibility proof.

## Ablation Study

### Refining difficult records

At 48 samples on [300,000 paired trials](sample-study/rates.csv), DiskQ
corrected 2,483 Coverage misses and lost 1,447 previous hits, a net gain
of 0.3453 pp. At 55 samples the gain was 0.1944 pp. Sensitivity to the
noise law limits this improvement.

**Table 7. Ablation of DiskQ’s refinement under equal noise power.**
The [diagnostic](sample-study/run.py) reuses 50,000 clean signals at
55 samples. For a disk radius $s$, both noises have mean complex power
$s^2/2$. Gaussian I and Q components each have standard deviation $s/2$.
The algorithms were unchanged. FB-ESPRIT uses a 28 × 28 Hankel matrix,
forward-backward averaging and a least-squares shift.

| Noise and maximum allowed error | Local FB-ESPRIT | Our Coverage | **Our DiskQ** | DiskQ vs FB-ESPRIT |
|---|---:|---:|---:|---:|
| Disk, 100 kHz | 88.340% | 98.850% | **99.056%** | +10.716 pp |
| Gaussian, 100 kHz | 88.254% | 94.982% | **93.590%** | +5.336 pp |
| Disk, 20 kHz | 59.864% | Unmeasured | **60.442%** | +0.578 pp |
| Gaussian, 20 kHz | 59.742% | Unmeasured | **50.136%** | **−9.606 pp** |

On the [diagnostic records](sample-study/noise.csv) at 100 kHz, the refinement
gained 0.206 pp over our earlier Coverage estimator under disk noise and
lost 1.392 pp under Gaussian noise. Table 1 compares both noise laws
with the independent NLS implementation. A hard support constraint can exclude
plausible pairs when residuals have unbounded tails. The experiment
measures the effect of the entire change in noise law.

### Changing the ten-sample gap weights

With a shared integrator, changing only the relative densities from
3:2:1 to 9:8:4 gave the following [paired differences](results/paired.csv).
Intervals are unadjusted normal 95% estimates using within-record differences
and the stratum weights on C.

| Population | Primary minus Original | 95% interval in pp |
|---|---:|---:|
| A | −1.095 pp | −1.160 to −1.029 |
| B | +3.878 pp | +3.746 to +4.010 |
| C | +0.297 pp | +0.243 to +0.351 |

On B, [5,859 previous misses became hits and 1,119 hits became misses](results/pair_counts.csv).
Most of the cost on A occurred near its lower edge. For
$0.075\le d<0.15$ there were 196 gains and 1,029 losses. At $d\ge0.30$
there were 22 gains and 44 losses. See the [gap breakdown](results/slices.csv).

## Limitations

- **Generality.** All observations are simulated. Random separations, the fixed 200 kHz test and the zero-miss slices answer different questions. At a fixed pair of 20.0 and 20.2 MHz, amplitude ratio 100 and radius 0.1, [48-sample DiskQ](sample-study/rates.csv) reached 86.760% and [adaptive acquisition](sample-study/adaptive_rates.csv) reached 94.825%.
- **Prior information.** Primary and DiskQ exploit population details and development trials. The classical baselines do not exploit all the same information. Identical records remove differences in input difficulty but leave these design advantages in place.
- **Computation.** Median [CPU time per record](sample-study/cost.csv) over three batched runs was about 59 µs for Coverage, 236 µs for DiskQ and 207 µs for calibration at 48 samples. Adaptive replay took 279 µs. At 100 MHz eight new samples arrive in 80 ns. These throughput measurements do not demonstrate real-time stopping. The [ten-sample run](results/comparison.log) timed the full panel of methods together.
- **Inference.** Bounds assume correct numerical evaluation and independent pseudorandom draws where specified. [Changing batch size](sample-study/small_rates.csv) shifted the 55-sample count by two. Neither bound uses certified interval arithmetic. The two bounds apply to different observation models.

## Discovery Process

The short-record study moved from residual-based decisions to averaging
plausible frequency pairs. Amplitude mismatch exposed a weakness in
SoftBox. Later estimators integrated the uncertain amplitudes and varied
the relative weight of small gaps. The [primary comparison plan](src/est/plan.md)
fixed Primary before the 320,000-record evaluation. The later sample
study fixed DiskQ before its scan. Supplementary verification draws,
calibration, stopping and noise stress tests are identified separately.
We retained the original choices after observing the results.

## Human–AI Collaboration

The human investigator selected the task, requested comparisons on
matched inputs and proposed the 99% sample-budget question. The AI
collaborator developed the estimators, simulations, numerical bounds
and retrospective report. The original model revision and total search
cost are unavailable. All verification here is internal.

## Reproducibility

[Paired NLS replay](sample-study/nls.md) · [Ten-sample instructions](REPRODUCTION.md) · [Literature reconstruction](paper-comparison/README.md) · [Sample-budget instructions](sample-study/README.md)

**Deployment and archival scope.** Use the [checked wrapper](deploy.py)
for new observations. It checks the peak absolute I or Q component of each
record before normalization or narrowing to complex128. Blind methods
accept peaks in `[2**-450, 2**450]`. The calibrated raw-amplitude fit
uses `[2**-32, 2**32]`. Adaptive checks cover only active prefixes.
Unsafe inputs are rejected. See [build instructions and examples](REPRODUCTION.md#checked-deployment).
This interface is unscored. All published measurements use the original
estimators and waveforms. The frozen source plans remain byte-for-byte intact as historical evidence;
English translations link back to the originals, and the derivations are
available in English.

The sample archive contains 2,210 distinct seed blocks covering 11,050,000
records across its studies. Paired audits reuse records. Noise and
necessary-bound tests use separate seeds. Source hashes detect changes
but do not establish an external registration date. From the experiment
directory, run these lightweight checks with Python 3.10 or newer.

```sh
python src/audit_results.py
python src/audit_samples.py
python paper-comparison/check_results.py
python src/figure.py --check
```

The checks verify archived arithmetic and figures. The linked guides give
the C++ builds, seeds and longer simulations needed to rerun predictions.

## Conclusion

**DiskQ resolves sub-bin tone pairs more often than either classical
baseline at the half-gap tolerance.** At 0.11 bin under disk noise,
its measured advantage over multistart NLS is 8.484 pp. When both errors
must be below one tenth of the separation, NLS leads by 1.388 pp under
disk noise and by 11.914 pp under Gaussian noise.

For the specified bounded noise population and half-gap tolerance,
**55 is the shortest confirmed fixed length**. The optimum remains
between 39 and 55 samples. The 48-sample calibrated result requires
a known weak magnitude. Adaptive acquisition reaches 99% on average
and sometimes requires 64 samples. The ten-sample rule meets only
the narrow-gap target with statistical support.

A credible public SOTA comparison still requires running current methods
and external implementations on a common, independently controlled
evaluation with identical information, noise, tolerance and sampling
budget. The adverse Gaussian result makes the precision criterion
particularly important.

## References

1. X. He, P. Liu and J. Wang. [Two-Point Resolution in Spectral Super-Resolution](https://arxiv.org/html/2605.04601v1). arXiv:2605.04601v1, 2026. Sections III and V, Figures 2 and 6.
2. S. K. Dondapati, O. Nitsure and S. Mulleti. [Super-Resolution via Learned Predictor](https://doi.org/10.1109/NCC63735.2025.10983629). National Conference on Communications, 2025. [Preprint](https://arxiv.org/html/2409.13326v1), Section IV and Figure 2.
3. R. Roy and T. Kailath. [ESPRIT—Estimation of Signal Parameters via Rotational Invariance Techniques](https://doi.org/10.1109/29.32276). IEEE Transactions on Acoustics, Speech, and Signal Processing, 1989.
4. G. H. Golub and V. Pereyra. [The Differentiation of Pseudo-Inverses and Nonlinear Least Squares Problems Whose Variables Separate](https://doi.org/10.1137/0710036). SIAM Journal on Numerical Analysis, 1973.
