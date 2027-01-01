# Two-tone super-resolution estimation contracts

## Ten samples across three gap ranges

Retrospective summary of the archived [estimator plan](src/est/plan.md),
[first bound plan](src/check/plan.md), [extension](src/check/fine/plan.md)
and [primary extension statistic](src/check/fine/product.md). The original
plans and code hashes remain in their run directories. Local hashes detect
edits but cannot establish when a choice was made.

### Observations and actions

For $j=0,\ldots,9$ and $t_j=(2j-9)/9$, a waveform contains

$$
y_j=a_-e^{it_j(c-d/2)}+a_+e^{it_j(c+d/2)}+n_j.
$$

A single rule returns two ordered positions from one complex waveform,
using its unit-norm direction. It may use the specified distributions and
interval boundaries. It cannot use absolute gain, the true gap, the sampled
stratum, labels, seeds, true noise level or other records. Positions are in
the exponent's location units. A ten-point DFT bin is $0.9\pi$ of these units.

The [generator](src/est/recheck.py) draws the center uniformly conditional
on both positions lying in $[-\pi/2,\pi/2]$. Phases are independent uniform
angles. The stronger tone is on either side with equal probability. The weak
amplitude is one before normalization and the amplitude ratio is log-uniform
on $[1,115]$. Each record has a log-uniform noise radius on $[0.002,0.1]$.
Given that radius, the ten complex errors are independent uniform draws
by area in the disk.

### Score and decision

A hit requires **both** absolute errors to be strictly less than $d/2$ after
sorting. Use all records. Invalid estimates miss and the primary fallback
is scored normally. The stricter $d/4$ score is secondary.

| Population | Log-uniform gap | Direct draws | Role |
|---|---|---:|---|
| A | [0.075, 1.65] | 105,000 | Hit rate ≥84% |
| B | [0.03, 0.075) | 115,000 | Hit rate ≥35% |
| D | [0.01, 0.03) | 60,000 | Component of C |
| C | [0.01, 1.65] | 40,000 | Hit rate ≥61% |

Pool the direct C draws into A, B and D **at scoring time only**. Estimate C
using the log widths of those three strata divided by $\log(165)$. Direct C
is an overlapping diagnostic. One waveform contributes once to that
stratified estimate. A simple mean over the 320,000 records would overrepresent
small gaps.

Accept `Primary` only if its three one-sided lower limits clear the targets
together. Use Bonferroni allocation $0.05/3$ per limit, Wilson for A and B
and a stratified normal approximation for C. Other methods are comparisons.
No per-range selection, tuning on this panel or substitution of the best
observed variant is allowed.

### Scope and budget

The fixed comparison covers 14 rules on the same inputs, including local
unitary ESPRIT, grid and continuous least-squares baselines, earlier fitted
and numerical estimators, and five weight settings sharing one integrator.
Only the proposed estimator must run without fitted parameter files. Older
fitted controls use the supplied weights. No runtime threshold was set.

Use separate simulation panels for the optional upper-limit study. Its
40,000-record first stage and 4,000-record extension cannot select or improve
the deployed predictions. The extension followed inspection of stage one.
The original discovery budget and full tuning history are unavailable.

## Fixed sample budget for 99% resolution

This later study has its own [plan](sample-study/plan.en.md). At a 100 MHz sample rate the true separation is 200 kHz. The center is uniform on a band of width 100/9 − 0.2 MHz centered at 20.1 MHz. Retain the phase, amplitude-ratio and bounded disk-noise laws above. The blind rule receives one consecutive complex record, uses its normalized shape, and returns two frequencies. Both sorted absolute errors must be strictly below 100 kHz. Report the population average. The 20 and 10 kHz criteria are secondary.

Scan 36 through 57 samples plus 64. Only DiskQ is the primary rule in this study. A lower confidence endpoint at least 99% establishes a pass. An upper endpoint below 99% establishes a miss. Otherwise the result remains open. After the scan, use the independent [54](sample-study/verify54.en.md) and [53](sample-study/verify53.en.md) checks without pooling. The final joint calculation uses total error 0.020 across 23 two-sided exact binomial intervals, 0.025 for 54, 0.004 for 53 and 0.001 across [two separate necessary-bound tests](sample-study/bound/plan.txt). Only those items share the 95% statement.

The [calibration study](sample-study/calibrated.en.md) supplies the received weak magnitude. The [sequential study](sample-study/adaptive.en.md) allows prefix-dependent stopping at 24 through 64 samples in steps of eight. Each has a separate confidence calculation. The [Gaussian comparison](sample-study/run.py) is a supplementary diagnostic at matched conditional power. Neither estimation nor stopping uses latent variables from the bound calculation.

## Selected literature conditions

The [earlier comparison](paper-comparison/README.md) reconstructs selected settings from He et al. with a fixed amplitude ratio of three, fixed phase and fixed disk radius per cell. Each cell has 10,000 trials. A boundary is the smallest tested separation with no misses there or at any larger tested separation on that slice. Fresh draws at the initial boundary check stability. The comparison uses the earlier SoftBox rule and local reconstructions of two classical methods. The authors' original waveforms and seeds were unavailable.
