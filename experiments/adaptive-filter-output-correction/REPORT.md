# Causal output correction for adaptive filters with a cumulative squared-error guarantee

**Evidence level** — Independently Tested

## Abstract

We study causal correction of an adaptive filter whose learning rule must
remain unchanged. The proposed rule uses a calibrated set of finite impulse
responses (FIRs) to limit each output change. If the set contains the
initial response and the drift and model-error bounds hold, **cumulative
squared error saved over the baseline covers the energy of the corrections
at every prefix**. The rule also reports a lower bound on the baseline's
realized root mean squared error (RMS).

**Fixed channels.** Each of 512 independent synthetic systems provided
8,192 calibration and 2,048 evaluation samples. Gain is relative to the
same normalized least mean squares (NLMS) filter with step 0.35. The last
two columns count systems where cumulative savings $G$ fell below zero
or below cumulative correction energy $E$ at least once.

| Method | Mean RMS ↓ | Mean gain in dB [95% interval] ↑ | Any $G<0$ ↓ | Any $G<E$ ↓ |
|---|---:|---:|---:|---:|
| Recursive least squares (RLS), forgetting factor 1 | **0.00881** | **19.81 [19.70, 19.92]** | 39 | 503 |
| Weaker cumulative constraint | 0.00936 | 19.29 [19.17, 19.40] | 0 | 511 |
| **Proposed correction** | **0.01270** | **16.57 [16.51, 16.64]** | **0** | **0** |
| Midpoint of the weaker rule and NLMS | 0.04298 | 5.960 [5.956, 5.964] | 0 | 0 |
| Pointwise projection | 0.06651 | 2.16 [2.14, 2.19] | 0 | 0 |

**RLS achieved the lowest full-sequence error among the tested methods.**
It beat the proposed rule in all 512 systems by a mean of **3.23 dB**
[3.17, 3.30]. Its excess loss over NLMS was confined to the first four
samples. With only $G\ge0$ required, the weaker rule gained 2.71 dB more
on fixed channels. With $G\ge E$ required, the proposed rule gained
**10.61 dB over the midpoint** and **14.41 dB over pointwise projection**.
Underestimating a jump of 0.50 as zero caused a mean **14.13 dB loss**.

The planned primary comparisons were against NLMS and pointwise
projection. The common-reference ranking, midpoint and additional prefix
diagnostics come from a [retrospective analysis](online/results/paired-baselines.json)
of the same systems.

## Problem

The baseline predicts $b_t$ before receiving $d_t=f_t+v_t$. The clean
response $f_t$ is unavailable in service. The detector must certify when
the realized RMS error exceeds 0.05. The correction must commit to $z_t$
at prediction time and preserve the baseline learner's own state.

$$
G_t=\sum_{i=1}^t[(b_i-f_i)^2-(z_i-f_i)^2],\qquad
E_t=\sum_{i=1}^t(z_i-b_i)^2 .
$$

Requiring $G_t\ge E_t$ for every prefix is equivalent to requiring that
doubling the output displacement would still give $G_t\ge0$ for every
prefix. The [contract](CONTRACT.md) specifies the information, latency
and decision criteria for each claim.

## Related Work

The [local RLS implementation](online/compare.mjs) starts at the same
estimate as NLMS, uses the inverse calibration Gram matrix and retains
all past observations. It provides a competitive fixed-channel estimate
without the proposed constraint. [Valin and Collings](https://arxiv.org/abs/1602.08609)
adjust the learning rate for echo cancellation. The present approach keeps
that update separate and requires an external bound on channel change.

[Li, Zha and Zhou](https://www.lamda.nju.edu.cn/liyf/paper/aaai17-safer-supplemental-materials.pdf)
establish the offline squared-loss projection argument.
[Sabag and Hassibi](https://proceedings.mlr.press/v130/sabag21a.html)
optimize causal filtering regret relative to a smoother with future
observations. [Zhang, Mattsson and Zachariah](https://arxiv.org/abs/2409.16041)
use FIR uncertainty for feedback controller improvement.
[Conservative contextual bandits](https://arxiv.org/abs/1611.06426)
impose a cumulative baseline constraint. We compare realized prediction
losses with a specific running causal baseline after every sample.
These objectives and information sets differ. All numbers here are local
measurements. The [review](online/PRIOR_ART.md) leaves priority open.

## Method

### Causal correction with a calibrated FIR set

For a reference row $x_i$, let the initial taps lie in
$c+A\theta$ with $\|\theta\|\le U$. Declare upper bounds $V$ on the total
Euclidean tap variation including drift before the first prediction and $D$ on the total norm of the clean modeling error.
For changes $\delta_i=z_i-b_i$, accumulate $p_t=\sum_{i\le t}x_i\delta_i$,
$E_t=\sum_{i\le t}\delta_i^2$ and $H_t=\sum_{i\le t}\delta_i(x_i^\top c-z_i)$.
Take $p_0=0$. The [causal rule](online/prefix.py) tries a move toward the
calibration center and shortens it by bisection until

$$
H_t\ \ge\ U\|A^\top p_t\|+V B_t+D\sqrt{E_t},
\qquad B_t\ \ge\ \max_{0\le k<t}\|p_t-p_k\|.
$$

Coordinate extrema of earlier $p_k$ give a conservative $B_t$. If no
trial passes, keep $b_t$. On the stated set, the saving through time $t$
is at least $E_t$ by [expanding both losses](online/THEORY.md).
A single sample can get worse. The baseline continues learning from
its own errors. [Calibration](online/CALIBRATION.md) is a separate step.

### Separation between detection and correction

Take a unit scalar input, at most one channel
switch and total variation at most 2. Let the baseline be $b=(0,1,0)$.
One adjacent pair must share a fitted value. Its least squared error is
$1/2$, attained by fitting the pair at $1/2$. Thus even the best admissible
clean sequence has RMS error $1/\sqrt{6}$ against the baseline.

Both $f^+=(0,2,2)$ and $f^-=(0,0,-2)$ are possible. Arbitrary additive
disturbance can make their observations identical. Their midpoint is $b$.
Write $G_f(z)=\|b-f\|^2-\|z-f\|^2$. For any proposed output,

$$
\frac{G_{f^+}(z)+G_{f^-}(z)}{2}=-\|z-b\|^2 .
$$

Any nonzero change increases error on at least one path, even with the
entire window available. In general, the smallest possible error norm is distance to the
feasible set. The best guaranteed full-window improvement in squared error
is squared distance to its closed convex hull. The [derivation](online/BOUNDARY.md)
also gives sharp examples at $m+K+1$ rows for full column rank, $m$ free
initial taps, a positive variation budget and at most $K\ge1$ switches, plus delay and output-grid limits.

## Experimental Setup

- [D](online/results/dynamic.plan.json) pairs each algorithm on the same
  simulated 32-tap system. Two paths alternate every 2,048 samples. Score
  the last 4,065 rows in window eight. Transfer cases include random timing.
- [P](online/results/prefix-final.plan.json) starts NLMS and the correction
  from a common 8,192-sample calibration. Score 2,048 samples, step size 0.35.
  Stationary Gaussian AR(1) reference and independent disturbance have
  coefficients 0.6 and 0.45, with standard deviations 1 and 0.15 respectively.
  Each group has one calibration and paired continuations.
- [Decision rules](online/LOCK.en.md) precede [D seeds](online/results/dynamic.seed.json)
  and [P seeds](online/results/prefix-final.seed.json). Rates use Wilson
  intervals. Mean dB gains average $10\log_{10}(\mathrm{MSE}_b/\mathrm{MSE}_z)$
  across groups. Mean and paired intervals use 10,000 group resamples.
  Intervals are individual 95% estimates. The separate 95% calibration
  event relies on the model.
- **Retrospective comparisons.** On the fixed P streams use NLMS 0.35
  throughout. Compute RMS within each group before averaging. Pair the
  proposed rule with each method $j$ before resampling or rounding,
  using $10\log_{10}(L_j/L_{\rm proposed})$ for group MSEs $L$. Count
  any prefix with $-G_t>10^{-8}$ or $E_t-G_t>10^{-8}$ separately.
  The additional intervals are descriptive and unadjusted for selection.

## Results

![Periodic versus random switching, common-reference gains for fixed channels and a paired jump control.](figures/comparison.png)

*D counts last-window alarms. P counts systems whose cumulative loss ever
exceeded NLMS. Each panel has 512 independent systems. Higher alarm rates
on these truly mismatched cases and larger gains are better. Fewer affected
systems are better. The TV rows require a total variation bound. The fixed
P comparisons include a retrospective reanalysis.*

| Locked claim | Matched result with 95% interval | Decision |
|---|---|---|
| D, general alarm | 54/512 or 10.55% [8.17, 13.51]. All four original clocks scored 0/512. | Reject. The lower limit misses 60%. The advantage lower limit of 8.01 points misses 20. |
| D, delayed correction with TV ≤2 | 462/512 or 90.23% [87.36, 92.51]. Gain 1.87 dB [1.78, 1.95]. | Retain for periodic switches. The lower limit clears 70%. The paired advantage lower limit is 85.35 points vs 30 required. No observed bound failures. |
| P, causal correction | 16.57 dB [16.51, 16.64]. Advantage over pointwise projection 14.41 dB [14.35, 14.47]. | Retain under the declared model. Both lower limits clear the thresholds. Zero of 512 groups failed an in-model check. |
| P, displacement capped at 0.05 | 4.30 dB [4.28, 4.32]. | Retain. The lower limit clears 0.5 dB. Cap and loss checks passed within tolerance. |

The `accept` in the [D record](online/experiments.jsonl) applies to the
conditional result. The general alarm failed. [D measurements](online/results/dynamic.json)
and [P measurements](online/results/prefix-final.json) include unrounded values.

**Fixed-channel alternatives.** The proposed rule reduced mean group RMS
from 0.08536 to 0.01270. Its paired advantage was −3.23 dB [−3.30, −3.17]
versus RLS and +3.78 dB [3.69, 3.87] versus NLMS at step 0.02. The latter
gained 12.79 dB [12.71, 12.87] over NLMS 0.35. In 39 systems RLS exceeded
NLMS 0.35 on 47 prefixes in total, all ending by sample 4. The median peak
excess among affected systems was $2.64\times10^{-6}$ squared-error units.
The maximum was $4.32\times10^{-5}$. With a tolerance of $10^{-4}$ no
system would have counted as worse. An observed zero count does not
establish the pathwise guarantee.

The original trial subprocesses took 339.74 seconds in total. The dense
32-tap [JavaScript rule](online/prefix.mjs) took a median 1.19 µs per sample
after warm-up, with 10,240 bytes in numeric arrays. Separate median
calibration time was 28.90 ms. The delayed solver took 169.69 ms per window.
[Timings](online/results/timing.json) exclude the baseline, simulation and
scoring. No FPGA area or end-to-end latency was measured.

## Ablation Study

**Cost of the energy requirement.** On fixed paths, relaxing the condition
to $G_t\ge0$ gave 2.71 dB [2.64, 2.79] more gain. That rule missed the
stronger target in 511 systems and still missed it at the final sample
in 503. For displacement $u$ the [identity](online/PRECISION.md)
$G(u/2)-\|u/2\|^2=G(u)/2$ gives a simple matched guarantee by halving
the weak rule's displacement. It implies both zero counts in the midpoint
row. The proposed rule gained 10.61 dB [10.55, 10.68] over this alternative.

**Baseline choice.** Keeping the calibrated center fixed gained 19.34 dB
[19.23, 19.46] over NLMS 0.35 but lost on some prefix in 39 systems.
The proposed rule increased error on 6.38% of individual samples.
Adding it to NLMS 0.02 yielded only 0.16 dB over that learner. Adding it
to RLS yielded 0.00 dB over RLS itself. These incremental gains use a
different denominator from the common-reference results.

Declaring a jump of size 0.50 led the rule to abstain. Declaring zero on
the same data gave **−14.13 dB** [−14.21, −14.06] and a losing prefix in
512/512 groups. Capping reduced the mean loss to 1.51 dB.

Random switch timing lowered TV detection to 31/512 (6.05%). In 337
systems an admissible path already explained the prediction within the
threshold. Another 144 remained unresolved. An independent assumption of
at most one switch certified all 512 in this case. That evidence alone
cannot license a change. [Accounting](online/results/accounting.json)

## Limitations

The clean response is unobserved in service. A calibration leak, unknown
drift or a long impulse response can invalidate the guarantee. In 36 reused
speech mixtures with a 2,048-tap tail, all 36 lost at some prefix. A naming
collision affected the original speech summary. Use the
[corrected accounting](online/VOICE_AUDIT.md) for the single-switch column.
These mixtures share calibrations and serve only as a stress test.
The real-arithmetic result does not establish a floating-point guarantee
for arbitrary conditioning or a fixed-width implementation.
The study did not measure end-to-end latency and memory under a common
implementation boundary for RLS and the corrected NLMS, or compare all
available methods on live acoustic data.

## Discovery Process

The [earlier check](mismatch/certificate/REPORT.md) missed every last-window
error in a switching experiment. In `probe` about 86% of the error energy
fell in the first 128 samples of each half-window. Shorter windows and
directional tests still fell short. `exchange` pursued a physical variation
bound. `prefix` and `box` shared evidence across successive corrections.
The [ledger](online/experiments.jsonl) retains three failures, including
a missing result field. All 24 development and verification batches and
both confirmation batches were used. [Notes](online/knowledge.md) separate
the later mathematical deductions from these decisions.
The initial report compared the correction's incremental benefit on
several learners. This revision adds a common reference and reconstructs
prefix losses without changing the locked candidates or decisions.

## Human–AI Collaboration

The user framed the LMS and online certification questions and requested
a direct comparison with the strongest alternatives. Codex implemented
the derivations, simulations and checks with Heuristic Discovery 0.5.0
and prepared the later common-reference analysis. External reproduction
remains open.

## Reproducibility

**The complete prefix panel is sensitive to the numerical backend.**
In a [controlled kernel comparison](REPRODUCTION.md#backend-sensitivity-and-a-controlled-intervention),
changing only the calibration radius at the input to the guard shifted an
early bisection step. The DCS comparison in group 219 then made 2,035
edits instead of 2,032. The frozen full check fails on these differences.
A [separate retrospective audit](REPRODUCTION.md#separate-audit-of-the-primary-claims)
reproduced the ordinary NLMS comparison and the adoption gates in that
run. This narrower result leaves the auxiliary discrepancies unresolved. An
[independent execution audit](AUDIT.md) on Debian confirmed the primary
claims while reproducing the full-panel failure; the audit was not blind
and does not constitute third-party replication.

[Commands and environment](REPRODUCTION.md) cover the offline checks,
[raw D](online/results/dynamic.jsonl.gz), [raw P](online/results/prefix-final.jsonl.gz),
and full replay. The [paired audit](online/paired_baselines.py) verifies
4,608 archived MSEs and 3,584 archived peak excesses, then cross-checks
the midpoint identity against [sample-wise replay](online/paired_baselines.mjs). From this directory run `python src/render_results.py`
to rebuild the comparison from the stored summaries with [Pillow](src/render_results.py).
The [original figures](online/figures.py) can also be regenerated without
a new search. Internal reruns check implementation and evidence integrity.

## Conclusion

For fixed channels, prefer RLS when full-sequence error is the objective
and the weaker rule when only cumulative non-inferiority is required.
The proposed correction is useful when the baseline must keep learning
independently, savings must cover correction energy, and calibration and
drift bounds are credible. The general alarm failed its target. With a
valid variation bound and a buffered window the delayed method met its
criterion for periodic switching. The next test requires new recordings
with independent drift and impulse-response tail measurements.

[PDF](online/output/pdf/adaptive-filter-output-correction-en.pdf) · [Detailed research report](online/REPORT.md) · [Proofs](online/BOUNDARY.md) · [Reproduction guide](REPRODUCTION.md)
