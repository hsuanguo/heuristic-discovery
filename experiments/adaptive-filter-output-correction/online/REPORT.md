# Online Output Correction for Adaptive Filtering with Cumulative Squared-Error Guarantees

**Evidence level** — Independently Tested

## Abstract

We study online output correction for a fixed baseline filter. The proposed method uses a finite impulse response (FIR) parameter confidence region obtained from a single calibration to bound the correction at each sample, while preserving the original filter's update rule. If the true initial parameters lie in the confidence region, and subsequent drift and modeling error satisfy the specified bounds, **from the start to any time, the reduction in cumulative squared error is at least the cumulative correction energy**. The same calculation provides a lower bound on the actual root-mean-square (RMS) error of the baseline.

**Comparison on fixed channels.** There are 512 independent synthetic systems, each calibrated using 8,192 samples and evaluated using 2,048 samples. All gains are relative to normalized least mean squares (NLMS) with step size 0.35; higher is better. Both count columns report the number of systems exhibiting the corresponding event at least once; lower is better.

| Method | Mean RMS ↓ | Mean gain dB [95% interval] ↑ | Cumulative error exceeded NLMS | Improvement below correction energy |
|---|---:|---:|---:|---:|
| Recursive least squares (RLS, forgetting factor 1) | **0.00881** | **19.81 [19.70, 19.92]** | 39 / 512 | 503 / 512 |
| Weakly constrained correction, cumulative non-degradation only | 0.00936 | 19.29 [19.17, 19.40] | 0 / 512 | 511 / 512 |
| **Proposed online correction** | **0.01270** | **16.57 [16.51, 16.64]** | **0 / 512** | **0 / 512** |
| Midpoint between weakly constrained output and baseline | 0.04298 | 5.960 [5.956, 5.964] | 0 / 512 | 0 / 512 |
| Pointwise projection | 0.06651 | 2.16 [2.14, 2.19] | 0 / 512 | 0 / 512 |

**Decision.** When only full-segment error matters, RLS was the best measured method, outperforming the proposed method on all 512 groups by an average of **3.23 dB** (paired 95% interval [3.17, 3.30]). RLS cumulative error exceeded NLMS only within the first 4 samples, with a maximum excess of $4.32\times10^{-5}$. When only cumulative non-degradation is required, the weakly constrained version gains an additional **2.71 dB** on fixed channels. When improvement must cover correction energy, the proposed method gains **10.61 dB** over the midpoint method satisfying the same condition and **14.41 dB** over pointwise projection. Incorrectly declaring an actual tap jump of 0.50 as zero costs the proposed method an average of **14.13 dB**.

The prespecified primary comparisons were the proposed method against NLMS and pointwise projection. The common-reference comparisons with methods including RLS, the midpoint method, and the per-prefix statistics are a [retrospective reanalysis of the same data](results/paired-baselines.json). The results support comparison only under the test conditions above.

## Problem

Let $x_t$ be the vector of current and past reference samples, $d_t=f_t+v_t$ the noisy observation, and $f_t$ the clean response visible only during evaluation. The baseline predicts $b_t$ from the known reference and past observations. The corrector commits $z_t$ before $d_t$ arrives; the baseline subsequently still updates using $d_t-b_t$. We study two tasks.

1. **Error detection.** Provide a lower bound $B_t\le R_t=\|b_{1:t}-f_{1:t}\|_2/\sqrt t$ on the error already incurred. Declare the error above threshold only when $B_t>0.05$. A zero lower bound does not rule out a large actual error.
2. **Online correction.** Let $G_t=\sum_{i=1}^t[(b_i-f_i)^2-(z_i-f_i)^2]$ and $E_t=\sum_{i=1}^t(z_i-b_i)^2$. The weak constraint requires $G_t\ge0$ for every prefix; our strong constraint requires $G_t\ge E_t$. By the squared-loss identity, the strong constraint is equivalent to cumulative error remaining no greater than the baseline when the entire correction trajectory is doubled. Whether this margin is necessary depends on the application.

The scope is limited to output error. Filter weights, parameter convergence rate, and future risk require separate evaluation. The [research contract (English translation)](CONTRACT.en.md) and [prespecified decision rules (English translation)](LOCK.en.md) define, respectively, general alarms, dynamic methods allowing full-window delay, and calibrated real-time methods. General alarms assume a stationary Gaussian AR(1) reference independent of the entire disturbance trajectory. Dynamic methods require a finite number of switches or an upper bound on total tap variation. Real-time methods require a fixed system during calibration and a constrained subsequent physical trajectory. The statistical risk budget is 5% per startup for each specified method.

## Related Work

| Baseline or prior work | Problem addressed and strengths | Scope of comparison with this work |
|---|---|---|
| [No-forgetting RLS and NLMS with two step sizes](compare.mjs) | Recursive identification from the same initialization; RLS has the lowest full-segment error on these fixed channels. | Direct comparison of clean-output error on identical inputs. Neither imposes a per-prefix constraint relative to another baseline. |
| [Li, Zha and Zhou, SAFER](https://www.lamda.nju.edu.cn/liyf/paper/aaai17-safer-supplemental-materials.pdf) | Uses convex projection to optimize offline worst-case improvement under squared loss. | We adopt the projection principle and investigate identifiability limits for nonconvex switching models and irrevocably committed outputs. |
| [Sabag and Hassibi, Regret-Optimal Filtering](https://proceedings.mlr.press/v130/sabag21a.html) | Optimizes worst-case regret in a linear state-space model relative to a smoother with access to future observations. | We compare against an actually running causal filter and require inequalities to hold for every prefix of the same true trajectory. |
| [Zhang et al., Safe Output Feedback Improvement with Baselines](https://arxiv.org/abs/2409.16041) | Designs baseline-protected feedback controllers for FIR identification uncertainty sets. | We change predicted outputs only, retain the original learning trajectory, and do not address closed-loop stability. |
| [Valin and Collings, closed-loop learning rate](https://arxiv.org/abs/1602.08609) | Adjusts the learning rate of an echo canceller based on estimated misalignment to adapt to time-varying environments. | Our method requires an externally credible variation bound. The methods were not compared on a common real-world echo task. |

[Cumulative baseline constraints](https://papers.neurips.cc/paper_files/paper/2017/file/bdc4626aa1d1df8e14d80d345b2a442d-Paper.pdf) and [finite-sample confidence sets](https://marco-campi.unibs.it/pdf-pszip/TAC-confidence%20set-TF.pdf) also have precedents. Our specific work applies the joint constraints on initial parameters, drift, and output residuals at every commitment, and quantifies the gap between detecting error and guaranteeing correction. Apart from the first row and the local baselines below, the literature addresses different tasks and evaluation quantities, and scores were not directly compared. The [search scope and evidence](PRIOR_ART.md) are insufficient to determine originality.

## Method

### Causal output correction using a parameter confidence region

Obtain an initial parameter set $h_0=c+A\theta,\|\theta\|\le U$ from a known physical range or [a single statistical calibration](CALIBRATION.md). The total tap variation from calibration to the current time is at most $V$, including displacement before scoring begins. The Euclidean norm of the clean-response residual relative to the FIR model over the entire segment is at most $D$. Here $D$ bounds modeling error; measurement noise is accounted for separately. Let $\delta_t=z_t-b_t,\ p_t=\sum_{i\le t}\delta_i x_i,\ E_t=\sum\delta_i^2,\ H_t=\sum\delta_i(x_i^\top c-z_i)$. Denote by $J_t$ the farthest distance from $p_t$ to the box formed by the coordinatewise extrema of all preceding $p_i$, including $p_0=0$. Define
$$
C_t=U\|A^\top p_t\|+VJ_t+D\sqrt{E_t}.
$$
First test the endpoint along the line segment from the baseline to the calibration-center prediction. If $H_t\ge C_t$ is not satisfied, approximate the largest feasible step by 14 bisection iterations. If no nonzero feasible step is found, retain the baseline. Simultaneously for all prefixes,
$$
G_t\ge E_t+2(H_t-C_t)\ge E_t,\qquad
R_t\ge\frac{E_t+H_t-C_t}{\sqrt{t E_t}}\quad(E_t>0).
$$
The proof uses the fact that the difference in squared losses is affine in the true response. Initial parameter uncertainty contributes the first term. Each tap change at time $j$ affects only samples from $j$ onward, with coefficient vector $p_t-p_{j-1}$; consequently the second term can be bounded by coordinatewise extrema. The third follows from Cauchy–Schwarz. Set $B_t=0$ when $E_t=0$. When the calibration event holds and the budgets cover the true trajectory, both bounds hold simultaneously for all prefixes. [Proof](THEORY.md) · [Python](prefix.py) · [JavaScript](prefix.mjs) · [Integer update](integer.py) · [Arbitrary-window comparisons](queries.py)

### Identifiability conditions for detection and correction

Let $S$ contain all admissible true outputs and $C$ be its closed convex hull. The maximum guaranteed squared-error improvement equals $d(b,C)^2$, whereas the smallest provable Euclidean norm of error already incurred equals $d(b,S)$. The former is achieved by projecting $b$ onto $C$; the latter depends on the feasible set itself. When $b\in C$ and $d(b,S)>0$, the error has a strictly positive lower bound, yet no nonzero correction can guarantee non-degradation for every feasible trajectory.

![Two true three-sample trajectories, their midpoint, and opposing gains and losses from changing only the last sample](figures/separation.png)

*Figure 1. Analytical example. The input is constantly 1, with at most one change and total variation at most 2. The midpoint baseline $(0,1,0)$ has RMS at least $1/\sqrt6$. The mean of feasible trajectories $(0,2,2)$ and $(0,0,-2)$ equals the baseline; the average improvement on the two from any correction equals the negative of its correction energy.*

The [boundary proof and executable examples](BOUNDARY.md) give three more specific conclusions, assuming an unanchored initial FIR, an arbitrary baseline, and deterministic per-trajectory guarantees.

1. With full column rank $m$, at most $K\ge1$ switches, and a positive total variation bound, separation between the two distances cannot occur in the first $m+K$ rows; a construction achieves it with $m+K+1$ rows.
2. When non-increase of loss is required over the complete output, the shortest lookahead allowing any nonzero correction equals the length of the shortest contiguous segment not explainable by the convex hull of possible outputs minus one. If **every prefix** must remain unharmed, the first action must also occur when the current baseline lies outside the feasible single-sample interval.
3. For $m+1$ rows, full rank, and integer-count inputs and outputs, let $a$ be the primitive integer vector with greatest common divisor 1 satisfying $X^\top a=0$. Set $R=a^\top a$ and $B=|a^\top b|-V\max_{j\ge2}\|\sum_{i\ge j}a_ix_i\|$. On a grid of width $2^{-p}$, a nonzero action producing strict improvement exists if and only if $2^{p+1}B>R$. Improvement covering at least the correction energy holds if and only if $2^pB\ge R$. This excludes additional output saturation. [lattice.py](lattice.py) uses exact integer and rational arithmetic.

### Delayed correction under finite switching and total variation constraints

The [switch-count approach](switches.py) finds the piecewise FIR that best explains the actual predictions. Every feasible truth must be at least that far from the baseline. When locations are unknown, enumerate every single switching point, using [segmented interval refinement](frontier.py) for multiple switches. The separate [total-variation approach](variation.py) eliminates the initial stationary column space, finds a unit vector $a$ orthogonal to it, subtracts total variation times the largest suffix norm from the projection score, and takes the positive part to obtain length $\ell$. The lower bound is $\ell/\sqrt L$, and replacing the full-window output with $b-\ell a$ saves at least $\ell^2$. Every iteration produces a valid lower bound. A feasible fit gives an upper bound on distance to the model set. The [full proof](DYNAMIC.md) distinguishes that upper bound from the unknown true error.

## Experimental Setup

- **Group D.** 32 taps. Two independent unit-norm FIRs alternate every 2,048 samples. The reference and measurement disturbance are AR(0.6) and AR(0.7), with standard deviations 1 and 0.15, respectively. The original DCS runs continuously over 8 windows of 4,096 samples; the final window begins at zero-based index 31, giving 4,065 rows. The main window starts immediately after a switch and contains another switch, making the initial transient favorable for detection. Additional scenarios use different substreams, with one warm-up window and one scoring window, and randomly selected switching positions between samples 256 and 3,555. `two` moves first to the midpoint of the two trajectories and then returns; `ramp` moves along a linear ramp; `shared` adds $0.35u_t$ as input crosstalk; `zero` sets predictions to the truth. The last scenario measures false alarms only. [Generation and scoring](dynamic.py) · [Source streams](track.mjs) · [Frozen file](results/dynamic.lock.json) · [Summary](results/dynamic.json) · [Raw grouped records](results/dynamic.jsonl.gz)
- **Group P.** Another 512 independent groups, each with an independent 32-tap unit-norm system and 8,192 calibration samples. The calibration reference is AR(0.6) and the independent disturbance is AR(0.45), with standard deviation 0.15. Neither parameters nor clean values are passed to the calibrator. The main test uses another 2,048 samples; all predictors share the calibration center. Baseline NLMS has step size 0.35 and adds 0.01 to the denominator. We compare pointwise projection, fixed center, mixing with noisy historical least squares with forgetting factor 0.99, weak and strong constraints, and the clipped version. Unit-forgetting RLS starts with the same inverse calibration Gram matrix. Small-step NLMS and RLS share the main input; declared and undeclared large jumps share another input. Additional DCS uses another substream with disturbance standard deviation 0.25. [Frozen file](results/prefix-final.lock.json) · [Checker](prefix_holdout.py) · [Simulation](compare.mjs) · [Summary](results/prefix-final.json) · [Raw grouped records](results/prefix-final.jsonl.gz)
- **Budgets and information.** Both datasets use fresh random strings drawn after the methods and evaluator were locked, regenerating channels, references, and disturbances. Group D's four original methods spend risk budgets separately according to their respective clocks. Each group in P spends its calibration risk budget only once; all subsequent conditions and retrospective queries share that event. The frozen P driver aborts and records failure upon degeneracy; all 512 groups actually obtained finite radii and were included in evaluation. Deployment should retain the baseline when the radius is infinite. Deliberate model violations are controls testing weaknesses only.
- **Statistics.** The principal unit is the group; samples, windows, and scenarios from the same system are not treated as new independent observations. Gain is the mean of per-group $10\log_{10}(\mathrm{MSE}_{\rm baseline}/\mathrm{MSE}_{\rm corrected})$. Positive decibels are better. Intervals for means and paired differences are two-sided 95% percentile intervals obtained by resampling whole groups 10,000 times; rates use Wilson 95% intervals. Interpret them separately, not as simultaneous confidence bands. Mathematical coverage of an error bound and these empirical intervals are distinct. Checks use tolerance $10^{-8}(1+|\text{target}|)$ or stricter. Zero observed failures in 512 groups correspond to a Wilson upper endpoint of approximately 0.745%. [Statistics code](paired.py)
- **Common-reference retrospective reanalysis.** For a fixed trajectory, let $L_j$ denote the full-segment MSE of method $j$ within the same group. Mean RMS is the mean of $\sqrt{L_j}$ over groups. Common-reference gain is the group mean of $10\log_{10}(L_{\rm NLMS\,0.35}/L_j)$, and the difference of the proposed method relative to $j$ is computed directly as $10\log_{10}(L_j/L_{\rm proposed})$. Pairing precedes resampling and rounding. For every method, define $G_t,E_t$ relative to the same NLMS and record whether each group ever exhibits $-G_t>10^{-8}$ or $E_t-G_t>10^{-8}$. These are two independent descriptive metrics. For methods that do not claim the second guarantee, that metric only describes the gap from the target condition. No multiple-comparison correction was applied for retrospective selection of the best method.
- **Previously seen speech.** Use spoken digits from six speakers in [FSDD v1.0.10](https://github.com/Jakobovski/free-spoken-digit-dataset/tree/v1.0.10) and responses from both sides in six AIR rooms from [OpenSLR 28](https://www.openslr.org/28/) for synthetic mixing. Reuse the [72 known source hashes](../round3/results/sources.json) from the earlier workspace. Independently synthesize 16,384 Gaussian reference samples for each room's calibration, allocating $0.05/6$, distinct from the subsequent speech input. Take 4,096 speech samples, reset history, and add a second speaker in the latter half. The reference physical system is a truncated, normalized 32-tap response; a long-tail 2,048-tap counterexample is also included. Only six calibrations are shared, and the 36 cross-pairings are not independent; no independent population intervals are given. [Script](voice.py)

## Results

### Error and constraint comparisons on fixed channels

![Paired gains and numbers of systems with cumulative error exceeding the baseline, using NLMS step size 0.35 as the common reference](figures/ordinary.png)

*Figure 2. Group P on fixed channels. All methods use the same test sequences, calibration results, and initial parameters. Gain describes the entire evaluation segment; the right-hand column counts groups with at least one prefix having cumulative squared error above the baseline.*

| Output method | Mean RMS | Mean gain dB and 95% interval | Cumulative error exceeded NLMS | Improvement below correction energy |
|---|---:|---:|---:|---:|
| No-forgetting RLS | 0.00881 | 19.81 [19.70, 19.92] | 39 / 512 | 503 / 512 |
| Fixed calibration center | 0.00930 | 19.34 [19.23, 19.46] | 39 / 512 | 512 / 512 |
| Weakly constrained correction | 0.00936 | 19.29 [19.17, 19.40] | 0 / 512 | 511 / 512 |
| **Proposed online correction** | **0.01270** | **16.57 [16.51, 16.64]** | **0 / 512** | **0 / 512** |
| NLMS, step size 0.02 | 0.01971 | 12.79 [12.71, 12.87] | 39 / 512 | 175 / 512 |
| Exponentially weighted mixing with noisy history | 0.03351 | 8.17 [8.10, 8.25] | 11 / 512 | 105 / 512 |
| Midpoint between weakly constrained output and baseline | 0.04298 | 5.960 [5.956, 5.964] | 0 / 512 | 0 / 512 |
| Proposed method, clip 0.05 | 0.05209 | 4.30 [4.28, 4.32] | 0 / 512 | 0 / 512 |
| Pointwise projection | 0.06651 | 2.16 [2.14, 2.19] | 0 / 512 | 0 / 512 |
| NLMS, step size 0.35 | 0.08536 | 0.00 (reference) | 0 / 512 | 0 / 512 |

**Full-segment error.** The proposed method's gain difference relative to RLS is **-3.23 dB [-3.30, -3.17]**, relative to the fixed center is -2.77 dB [-2.85, -2.69], and relative to small-step NLMS is +3.78 dB [3.69, 3.87]. RLS has lower full-segment error in all 512 groups. Cumulative error exceeded NLMS in 39 groups across a total of 47 prefixes, with the latest occurring at sample 4. Across affected groups, the median of each group's maximum excess is $2.64\times10^{-6}$, with a maximum of $4.32\times10^{-5}$, in units of cumulative squared error. Using a descriptive threshold of $10^{-4}$, zero RLS groups exceed the baseline.

**Cost of the constraint.** The proposed method's gain difference relative to the fixed-trajectory weakly constrained version is **-2.71 dB [-2.79, -2.64]**. The weak version satisfies cumulative non-degradation, but 511 groups exhibit $G_t<E_t$ at some point, of which 503 still do not satisfy the strong constraint at the last sample. Taking the midpoint restores the strong constraint. The proposed method's gains relative to the midpoint and pointwise projection are **+10.61 dB [10.55, 10.68]** and **+14.41 dB [14.35, 14.47]**, respectively. Both midpoint counts are derived from the weak method's prefix records and the scaling identity.

**Error lower bound.** The group mean of the baseline RMS lower bound is 0.08138; the mean of the per-group lower bound to truth ratio is 95.34%. Mean actual squared-error reduction per sample is 0.007134, the computed lower bound is 0.006633, and correction energy is 0.006624.

![Actual baseline and corrected RMS, reported lower bound, cumulative improvement, and guaranteed improvement for the first prespecified holdout trajectory](figures/trajectory.png)

*Figure 3. The first trajectory of Group P, not the population mean. Values are shown every 16 samples after sample 16. The final actual saving is 15.16 and the guarantee is at least 14.38, both in units of cumulative squared error.*

**Combined failures in applicable groups: 0/512.** Includes checks of calibration coverage, prefixes for every valid condition within a group, arbitrary proposals, upper- and lower-bound queries, and the integer subset. Prespecified adoption thresholds were an error-group rate no higher than 7%, lower endpoints of the strong version's gain intervals versus the original baseline and pointwise projection above 1 and 0.5 dB, respectively, together with checks of out-of-model upper bounds relative to the center and clipping. The observed lower endpoints were 16.51 and 14.35 dB, respectively; the clipped method's primary gain lower endpoint was 4.28 dB, exceeding its 0.5 dB threshold. The largest observed displacement of the clipped version was 0.050000000000000266, within tolerance. All checks passed.

### Sensitivity to baseline choice and model mismatch

![Gain intervals for strong correction in nine conditions and the relative performance of clipping and the calibration center; missing a jump makes improvement negative](figures/shifts.png)

*Figure 4. Each condition contains 512 groups. Gain here is the change produced by adding correction to the baseline in each row. The RLS row's 0.00 dB indicates that correction provides no further benefit, addressing a different question from RLS's own gain of 19.81 dB relative to NLMS in Figure 2. The last two rows use identical inputs, trajectories, and baseline, changing only the declared total variation bound.*

| Environment | Strong guarantee dB and 95% interval | Clipped dB | Fixed center dB | Final alarms / true threshold exceedances | Groups ever harmed |
|---|---:|---:|---:|---:|---:|
| NLMS, step size 0.35 | 16.57 [16.51, 16.64] | 4.30 | 19.34 | 512 / 512 | 0 |
| NLMS, step size 0.02 | 0.16 [0.11, 0.22] | 0.16 | 6.55 | 0 / 0 | 0 |
| RLS, forgetting factor 1 | 0.00 [0.00, 0.00] | 0.00 | -0.46 | 0 / 0 | 0 |
| Quiet, disturbance standard deviation 0.005 | 0.00 [0.00, 0.00] | 0.00 | -10.68 | 0 / 0 | 0 |
| Crosstalk introduced only after calibration | 23.37 [23.30, 23.44] | 1.12 | 30.30 | 512 / 512 | 0 |
| Jump 0.06, budget 0.06 | 1.24 [1.10, 1.39] | 0.90 | 3.65 | 96 / 512 | 0 |
| Gradual change in two directions, budget 0.08 | 1.27 [1.12, 1.42] | 1.01 | 7.86 | 166 / 512 | 0 |
| Jump 0.50, budget 0.50 | 0.00 [0.00, 0.00] | 0.00 | -14.47 | 0 / 512 | 0 |
| **Out of bounds**, jump 0.50, budget 0 | -14.13 [-14.21, -14.06] | -1.51 | -14.47 | 512 / 512 | 512 |

“0 / 0” is a pair of counts, meaning that no group exceeded the threshold. When the bound matches the actual jump, all 512 groups exceed the threshold and the method retains the original prediction. When this bound is incorrectly set to zero, every group raises an alarm, and cumulative and full-segment losses exceed the baseline in all groups. Clipping limits the observed average loss in this condition to 1.51 dB; the general guarantee is only that **RMS on any interval can increase by at most an additional 0.05**. There is no general decibel bound.

Crosstalk beginning only after calibration can bias the baseline estimate while the physical trajectory remains within the confidence region, so the guarantee continues to apply. Injecting $0.30u_t$ into the calibration disturbance places the true initial parameters outside the region in **512/512** groups. The separate DCS auxiliary scenario improves by 16.89 dB [16.79, 17.00]; because the input conditions differ, it cannot be ranked directly against the main NLMS. The baseline RMS of small-step NLMS is already only 0.01971, and online correction gains only 0.16 dB; no-forgetting RLS is unchanged.

### Dynamic alarms and full-window correction

![Alarm rates with Wilson confidence intervals under each assumption in the final window of Group D](figures/motion.png)

*Figure 5. Group D. Every method uses the same 512 dynamic outputs. Every group's actual RMS exceeds 0.05. Detection rates should not be used to select winners across different physical assumptions.*

| Constraint and algorithm | Detection count and rate | Wilson 95% interval, % | Mean RMS lower bound |
|---|---:|---:|---:|
| Original C, full window | 0 / 512 · 0.00% | [0.00, 0.74] | 0.00002 |
| Original C, 1,024 samples | 0 / 512 · 0.00% | [0.00, 0.74] | 0.00001 |
| Original C, 512 samples | 0 / 512 · 0.00% | [0.00, 0.74] | 0.00001 |
| Original C, 256 samples | 0 / 512 · 0.00% | [0.00, 0.74] | 0.00001 |
| Original assumptions, spherical projection | 54 / 512 · 10.55% | [8.17, 13.51] | 0.02039 |
| Additional finite-memory assumption | 294 / 512 · 57.42% | [53.10, 61.63] | 0.06442 |
| Additional history-independence assumption | 335 / 512 · 65.43% | [61.21, 69.42] | 0.07580 |
| Total variation ≤ 2, 256-row joint shrinkage | 10 / 512 · 1.95% | [1.06, 3.56] | 0.02115 |
| Total variation ≤ 2, at most 16 exchanges | 177 / 512 · 34.57% | [30.58, 38.79] | 0.04136 |
| **Total variation ≤ 2, at most 64 exchanges** | 462 / 512 · 90.23% | [87.36, 92.51] | 0.08279 |
| At most one switch, remove one block | 504 / 512 · 98.44% | [96.95, 99.21] | 0.07481 |
| At most one switch, enumerate all switching points | 512 / 512 · 100.00% | [99.26, 100.00] | 0.15441 |
| At most two switches, grid refinement | 512 / 512 · 100.00% | [99.26, 100.00] | 0.09934 |
| At most three switches, grid refinement | 512 / 512 · 100.00% | [99.26, 100.00] | 0.07708 |
| At most four switches, grid refinement | 503 / 512 · 98.24% | [96.69, 99.07] | 0.06354 |

**The approach retaining the original assumptions does not pass.** No overestimation was observed in the spherical method's 8 reports. Its detection rate interval lower endpoint of 8.17% is below 60%; differences versus all four independent original clocks are 10.55 percentage points, with a paired lower endpoint of only 8.01 percentage points, below 20 percentage points. The historical approach's point estimate above 60% depends on additional information and cannot substitute for the criterion under the original assumptions.

**With a given total variation bound, the preselected approach passes.** The lower endpoint of 87.36% exceeds 70%; improvement over the 256-row block method is 88.28 percentage points [85.35, 91.02], with the lower endpoint exceeding 30 percentage points. Across all applicable checks for the deterministic method, 0/512 groups exhibited violations. Mean original RMS was 0.21864, versus 0.18027 after full-window correction, yielding paired gain 1.87 dB [1.78, 1.95]. This requires waiting until the end of the entire window.

### Information constraints and numerical solver error

![Numbers of groups split by scenario into certified cases, unresolved numerical gaps, and cases with an acceptable explanation](figures/ambiguity.png)

*Figure 6. Retrospective accounting of the saved 64-iteration results. An alarm can be raised when the lower bound exceeds 0.05. If a feasible trajectory with error no greater than 0.05 is found, the total variation constraint alone cannot guarantee an alarm. Between these cases, a numerical gap remains.*

| Scenario | Original RMS | Certified | Unresolved | Acceptable explanation | Single-switch detections | Delayed correction dB and 95% interval |
|---|---:|---:|---:|---:|---:|---:|
| Fixed period | 0.2186 | 462 | 46 | 4 | 512 | 1.87 [1.78, 1.95] |
| One random switch | 0.1710 | 31 | 144 | 337 | 512 | 0.78 [0.73, 0.83] |
| Two half-amplitude movements | 0.1624 | 0 | 91 | 421 | Not applicable | 0.35 [0.32, 0.38] |
| Continuous ramp | 0.0948 | 0 | 1 | 511 | Not applicable | 0.20 [0.17, 0.22] |
| Switch and input crosstalk | 0.3909 | 37 | 138 | 337 | 512 | 0.10 [0.09, 0.10] |
| Exact output match | 0.0000 | 0 | 0 | 512 | 0 | No error |

Except in the exact-match scenario, all 512 groups in every scenario truly exceed the threshold. For random switches, any deterministic method using only $V\le2$ and arbitrary disturbances can guarantee alarms on at most **175/512** groups in this batch. Of these, 31 groups are certified and the remaining 144 are unresolved. For the ramp, at most **1/512** groups remain potentially detectable. This upper bound is specific to this batch of observations, these feasible sets, and the threshold. It follows from the feasible explanations already found, independently of solver iteration count. If at most one switch is additionally known, the switch-count criterion detects all 512 randomly switched groups. The switch-count constraint alone does not establish a correction guarantee. [Supplementary accounting](results/accounting.json)

### Stress test on previously seen speech

| 36 pairs per row | Mean improvement dB | Ever harmed | Harmed at end | Per-sample evidence violation | Single-switch bound overestimation |
|---|---:|---:|---:|---:|---:|
| 32 taps, fixed, budget 0 | 41.74 | 0 | 0 | 0 | 0 |
| 32 taps, switch, budget 2 | 3.12 | 0 | 0 | 0 | 0 |
| **Out of bounds**, switch, budget 0 | 5.85 | 10 | 3 | 36 | 0 |
| **Out of bounds**, 2,048-tap long tail | 3.25 | 36 | 6 | 36 | 12 |

The short 32-tap responses and strong interference from the added second speaker favor retaining the original calibration center; the high score on the fixed scenario reflects this synthetic task only. When a switch is undeclared, the number of groups violating the per-sample evidence and the number actually harmed differ. With the long tail, all 36 groups experienced cumulative harm. The single-switch method also overestimated error in 12 groups because the 32-tap model omitted the response tail. A field with a duplicate name was overwritten when merging the original records; the rightmost column above uses [independently saved retrospective reanalysis of identical inputs](results/voice.accounting.json), and the corresponding original summary column is invalidated. All other columns have been individually verified. See the [correction record](VOICE_AUDIT.md).

### Resources

[Timing](results/timing.json) repeats measurements on the first locked input on a Core Ultra 7 265KF. The JavaScript sample loop runs 21 trials after 10 warm-ups; Python with single-threaded BLAS runs 11 trials after 1 warm-up. The latter includes allocations within the function. Both exclude data generation, file I/O, and out-of-model scoring. Times below exclude the baseline itself.

| Task | Median runtime | 90th percentile | Main resources |
|---|---:|---:|---|
| 32 taps, per sample, JS | 1.19 μs/sample | 1.25 μs/sample | Numeric arrays 10,240 bytes, plus objects and runtime, $O(m^2+14m)$ |
| Calibration, 8,192 samples | 28.90 ms | 37.55 ms | Thin QR, correlation FFT, 6 covariance segments and cross matrices; retained $Q$ is 8,161 × 32 |
| One switch | 29.69 ms/window | 36.27 ms/window | Bidirectional residual scan, typically $O(Lm^2)$ |
| At most four switches, four refinement rounds | 49.82 ms/window | 88.04 ms/window | Dynamic programming and interval caching, mean 2,632 interval fits |
| Total variation, at most 64 exchanges | 169.69 ms/window | 206.90 ms/window | Design, orthogonal basis, feasible atoms and active set; arrays of order $O(L(m+j))$ |

Calibration and replay queries depend on Python and NumPy. Deploying only the online component can export the center, inverse triangular matrix, and radius to JS and discard $Q$. The integer online core requires only the Python standard library. No external prediction services or trained weights are required. Total subprocess wall-clock time for all 26 original record batches was 339.74 seconds, including 133.95 seconds for two independent tests and three failures, and excluding analysis, literature searches, and subsequent verification.

The JS main-program source is 3,467 bytes, with another 704 bytes for the clipping subclass. The integer-core source is 5,438 bytes. These source sizes exclude the interpreter, dependencies, user baseline, input buffers, calibration exports, and documentation. Process peak memory and hardware area were not measured.

## Ablation Study

- **Shared trajectory constraint.** The per-sample strong method modifies 99.52% of samples in the main condition, with 75.84% of all samples modified despite being within the pointwise feasible interval. Pointwise projection retains the baseline prediction at these positions. The cost of shared prefix constraints is that instantaneous error increases for 6.38% of samples; the guarantee applies only to cumulative quantities since startup. An auxiliary experiment permits reverse-direction proposals and still checks their cumulative bounds.
- **Simple scaling control.** Under squared loss, taking the midpoint of any cumulatively non-degrading trajectory and the baseline yields a strong guarantee. From the saved baseline and weak-rule RMS values, the triangle inequality implies the group mean improvement of the midpoint strategy in the main condition must lie between 5.1166 and 7.0325 dB, with the per-sample strong rule gaining at least another 9.5409 dB on average. This is a deterministic bound based on archived scalars. Retrospective replay gives midpoint gain 5.960 dB, within that interval. For weak correction $u$, the identity $G(u/2)-\|u/2\|^2=G(u)/2$ guarantees the midpoint method satisfies the strong constraint. [Derivation](PRECISION.md) · [Accounting values](results/midpoint.json)
- **Upper bound on the drift term.** Development-group `box` replaces the global length bound with a coordinate-extrema box, increasing average gain for small jumps from 0.36 to 1.48 dB and modification rate from 13.61% to 35.97%. The corresponding jump condition in independent Group P gives 1.24 dB; interpret it separately from development results.
- **Radius and retrospective selection.** Mean actual center RMS during Group P calibration is 0.00931. The radius using only the matrix trace is 0.03555, the triangular upper bound is 0.02036, and incorporating the symmetric cross matrix yields 0.01789, all divided by the square root of the number of scored rows. All 512 groups can certify center RMS no greater than 0.05 on the calibration segment. Retrospectively selecting one candidate from 24 offsets in each group, 346/512 groups can simultaneously certify that the center is better on the entire segment of another type of input, its middle segment, and 256 rows selected by prediction differences. No actual truth violations were observed for in-model queries.
- **Variation solver.** In Group D, 64 exchanges improve detection over 16 by 55.66 percentage points [51.37, 59.96]. Enumerating all single-switch locations certifies on average an additional 0.07960 RMS [0.07544, 0.08388] over removing one block. Increasing the allowed number of switches increases the set of explainable trajectories and reduces the lower bound. This does not show that the true system switched multiple times.

![Paired improvement, actual modification fraction, and maximum observed comparison bit width for integer inputs and outputs](figures/integer.png)

*Figure 7. The first 128 systems of Group P, using another 1,024 samples each. The integer corrector performs no general division or square root at runtime. Bit widths are measured values of the comparison quantities in two accepted states.*

| Input/output bit depth | Improvement dB and 95% interval | Modification rate | Maximum observed comparison bit width | Failures |
|---|---:|---:|---:|---:|
| 8 | 7.87 [7.55, 8.15] | 55.34% | 71 | 0 / 128 |
| 12 | 13.08 [12.84, 13.30] | 95.19% | 87 | 0 / 128 |
| 16 | 13.05 [12.84, 13.25] | 97.34% | 103 | 0 / 128 |

The original signal unit per count is $2^{4-b}$, rounded to an integer and clipped to the signed $b$-bit range. The actual truth is defined using the quantized reference, while original NLMS updates still use floating point. No baseline output saturation was observed. The 12-bit and 16-bit intervals overlap, so we cannot conclude that 12 bits is better. These 8/12/16-bit depths differ in meaning from the [minimum fractional bit count for the unanchored special case](BOUNDARY.md). The latter is the output-grid resolution permitting correction; the former is the total bit width of integer inputs and outputs for an installed ellipsoid. If the reference is truly continuous-valued, initial taps are unbounded, and only the baseline and output are constrained to the same grid, almost everywhere no nonzero correction can guarantee non-degradation on all possible trajectories even over the complete sequence. If a finite tap range is additionally given, the [midpoint rounding criterion](PRECISION.md) yields a sufficient bit depth.

## Limitations

1. Fixed-channel results depend on a long calibration segment and a relatively large NLMS step size. When the original filter can be replaced and only full-segment error matters, measured results favor RLS. Simply freezing the center also has lower error, but under low noise it is 10.68 dB worse than the corresponding baseline. RLS, NLMS, and the proposed method were not timed within the same resource measurement boundary, so these results cannot establish relative computational efficiency.
2. Actual calibration independence, total drift, and tail energy may not be verifiable from current observations. When the model is violated, the claimed evidence can be invalid. Clipping bounds only the absolute magnitude of additional error. Real long echoes, nonlinear speakers, and closed-loop feedback are not yet covered.
3. All cumulative guarantees in this work specify a starting point. The full-window method cannot deliver without delay, and the per-sample method cannot attribute cumulative improvement to each individual sample. Guarantees for a complete block do not extend to arbitrary truncations.
4. Floating-point checks are not universally machine-verifiable certificates, particularly in the presence of ill-conditioned rank, very large coefficients, and accumulation error over long durations. The integer enclosure only provides rational containment of the given floating-point region. There is no fixed-length overflow-free proof, and no FPGA, DSP, or end-to-end system latency test has been performed.
5. The distributions of both new synthetic test sets were known in advance; descriptive secondary analysis and previously seen data cannot raise the evidence level. The tests do not constitute external replication. Relevant literature already covers offline projection, conservative decisions, and parameter confidence regions; equivalent precedents for this potential contribution may exist.

## Discovery Process

Individual plans, falsification conditions, adoption decisions, and costs are retained in the [per-trial records](experiments.jsonl) and [knowledge.md](knowledge.md).

| Stage | Record IDs and evidence motivating decision changes |
|---|---|
| General alarms | Across 96 development streams in `probe`, the first 128 rows of each half-window accounted for 86.16% of error energy. Shorter windows still detected nothing. `angular`, `pairs`, and `shape` remained weak when individually strengthening correlation scores; diagnostics using true locations were not admitted as candidates. |
| Historical information | `neighbor` and `folds` used fitting directions on both sides; `prior` predicted using past phases. Known patterns helped, but new assumptions and sensitivity to timing prevented direct replacement. |
| Calibration | Short segments in `tube` often failed to yield a finite bound. `closed` failed because error text became embedded in a generated file. `radius` self-consistently reduced the radius using a covariance envelope of the actual disturbance, retaining the fixed-FIR assumption. |
| Switching and drift | `path` failed numerical regression near interpolation. `switches` directly refitted near-zero costs. `refine` split only cells used by the optimistic trajectory. `water` showed that one direction per block was insufficient; `exchange` switched to whole-window jump atoms. |
| Per-sample correction | `prefix` confirmed that sharing the initial parameters allowed modification of samples within pointwise feasible intervals. `box` tightened the variation upper envelope. `algebra`, `counts`, and `stress` checked counterexamples, fixed-point costs, the fixed center, weak constraints, and clipping. |
| Freezing and verification | `dynamic` was frozen after `track-smoke`. `guard-smoke` mistakenly connected to an older auxiliary driver missing a field; its error log was retained, and `prefix-final` was frozen only after `guard-io` checked the new driver on the same development inputs. The duplicate-field conflict in `voice` received a separate [strict identical-input audit](VOICE_AUDIT.md). |

Selection stopped after 24 development and verification batches and two independent tests. The initial report separately computed gains from adding correction to different baselines, omitting comparison of RLS itself against the main NLMS. This revision uses the original sequences and original methods to supplement the common-reference table, midpoint method, and prefix statistics, retaining all prespecified decisions.

## Human–AI Collaboration

The user proposed shifting the research direction from LMS update rules to online misalignment certification and requested direct comparison against strong existing methods. Codex used Heuristic Discovery 0.5.0 to organize the original experiments, completing the implementation, derivations, freeze, verification, and supplementary retrospective reanalysis. The models, thresholds, budgets, and selection rules are specified in the [research contract (English translation)](CONTRACT.en.md). Independent testing refers to newly generated channels, inputs, and disturbances; there has been no third-party replication.

## Reproducibility

[Instructions and versions](REPRODUCTION.md) · [Complete plan ledger](experiments.jsonl) · [Frozen-file verification](audit_locks.py) · [Replay](replay.py) · [Figure scripts](figures.py) · [Independent numerical identities](results/algebra.json) · [Analytical examples](demo.py)

All 23 successful records replayed in a separate directory on the same machine agree with the saved results, including both sets of 512-group tests. The remaining 3 records retain their failure sources and logs and are excluded from the success count. Speech accounting reproduced each original record before restoring the overwritten field. Additional checks cover cross-language prefixes over 2,880 samples, 1,200 comparisons, 3,072 integer-support calculations, and exact identities for the shortest block. All static figures are drawn from records or the three-sample analytical example. The [supplementary accounting script](paired_baselines.py) and [sample-by-sample replay](paired_baselines.mjs) verify 9 saved MSEs and 7 originally saved cumulative excesses for every fixed system, and cross-check midpoint MSE by direct calculation. See the [common-reference comparison data](results/paired-baselines.json). Run `python -B -X utf8 brief_en.py` to reconstruct the [English PDF](output/pdf/adaptive-filter-output-correction-en.pdf) from saved results. Run `python -B -X utf8 figures.py` to reconstruct the seven English figures. A subsequent [independent execution audit](../AUDIT.md) confirmed the headline claims while reporting 129 auxiliary differences in the complete portable comparison on Debian.

## Conclusion

For systems requiring lower bounds on error improvement for every prefix, with reliable calibration and subsequent variation bounds, the proposed method outperforms pointwise projection and the midpoint approach in this trial. When only cumulative non-degradation on fixed channels is required, the weakly constrained version achieves lower full-segment error. When optimizing only full-segment error, no-forgetting RLS is the best-performing option in this test.

Without initial calibration, a known switch count can support delayed detection, but detecting error alone is insufficient to determine a correction direction. With a credible total variation bound and permission to wait for the entire window, delayed correction passes the prespecified criteria only in the tested periodic-switching condition. General alarms under the original assumptions fail to meet the target. Before deployment, independently collected long-tail responses, moving channels, and double-talk conditions should be used to test whether the specified $V,D$ cover the true trajectory.
