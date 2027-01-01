# Halving, rounding, and the limits of guarantees

This supplementary derivation addresses two questions. Can a strong guarantee be obtained by simple scaling? When the correction direction is known to be right, is direct rounding safe? The bounds here are algebraic consequences; they do not correspond to additional screening or new experiments.

## 1. An exact scaling relation between weak and strong conditions

For fixed baseline $b$ and true output $f$, denote the squared-loss improvement of correction $u$ by
$$G_f(u)=2u^\top(f-b)-\|u\|^2.$$
For any $\alpha\ge0$,
$$
G_f(u)-\alpha\|u\|^2=\frac{G_f((1+\alpha)u)}{1+\alpha}.
$$
Therefore, if a trajectory $w=b+u$ is no worse than the baseline on every prefix, **taking its midpoint with the baseline** guarantees on every prefix that improvement covers at least the actual correction energy. This holds for any set of possible true outputs. As long as baseline learning is unaffected by the modification, scaling can be implemented sample by sample. The identity agrees with the [relationship between relaxed operators and strong quasi-nonexpansiveness in projection algorithms](https://arxiv.org/pdf/1702.00812#page=5). Thus merely deriving the strong guarantee is insufficient to support a novelty claim.

This transformation maps the entire weak feasible set to the strong feasible set. It does not guarantee that the outputs of two particular online greedy policies are proportional. In the experiment, both choose the largest admissible correction toward the calibration center, with a proposal endpoint at every step and their past outputs already locked. Bisection along the entire trajectory and halving the weak output are not equivalent.

**Rejecting the simple explanation using original scalar results.** The P-group records contain the MSE of the baseline, weak output, and strong output, but not the complete weak trajectory for each group. Let the baseline and weak prediction RMS for one group be $b_0,w_0$, respectively. The triangle inequality bounds the midpoint RMS between $|b_0-w_0|/2$ and $(b_0+w_0)/2$. Convert each group to decibels first, then average: the midpoint's mean gain over the 512 groups in the main condition must lie between **5.1166 and 7.0325 dB**. The direct sample-by-sample strong rule achieved **16.5734 dB**, giving an average gain at least 9.5409 dB higher across these groups. Even in the least favorable group, the difference is at least 7.2243 dB.

This is a deterministic interval derived from the existing scalar results, not a statistical confidence interval, and it does not claim an exact midpoint gain. A more intelligent weak rule cannot be ruled out. The full evidence package contains `scale_check.py` and `results/midpoint.json`, which use only the three MSE values in `prefix-final.jsonl.gz`.

## 2. Continuous inputs and discrete outputs can be entirely incompatible

Return to the [model with unrestricted initial taps](BOUNDARY.md). To protect at least all static outputs $f=Xh,\ h\in\mathbb R^m$, the improvement is affine in $h$ and unbounded below unless $X^\top u=0$. This is only a necessary condition for deterministic non-deterioration for every possible true output. The conclusion changes if only average performance or protection over a finite set is required.

Suppose the joint distribution of the current reference samples $u_{1:n}^{\rm ref}$ is absolutely continuous with respect to Lebesgue measure, and these samples form a column of the lagged matrix $X$. Both the baseline and modified outputs lie on the same discrete grid $\Delta\mathbb Z$. Any nonzero modification can be written as $\Delta k$ for a nonzero integer vector $k$. For each fixed $k$, the inputs satisfying $(u_{1:n}^{\rm ref})^\top k=0$ form a measure-zero hyperplane. The set of integer vectors is countable, so their union remains measure zero.

**Conclusion.** Almost all such inputs admit no nonzero grid correction, even after observing the complete segment. Taking the countable union over all finite segments does not change the result. The correction direction may be selected according to the actual input. This applies to genuinely continuous inputs, not to references already quantized to integers, nor to settings with a known finite tap range. The former is addressed by [lattice.py](lattice.py); the latter follows below.

## 3. Safe rounding given a finite physical range

Consider a block of length $n$ with baseline $b$ and real-valued proposal $z$. Suppose that for every admissible $f$,
$$
\|b-f\|^2-\|z-f\|^2\ge g>0,\qquad \|z-f\|\le M.
$$
A conservative upper bound from [Queries.rms](queries.py), multiplied by $\sqrt n$, can give $M$ for the fixed model. With an [initial ellipsoid and variation budget](THEORY.md), another simple sufficient bound is
$$
M=\|z-Xc\|+U\|XA\|_{\rm op}+V\|X\|_{\rm op}+D .
$$
The operator norm of each suffix truncation is at most $\|X\|_{\rm op}$, so the bound holds. $D$ is the upper bound on the Euclidean norm of the defect over the entire segment.

Round the midpoint $m=(b+z)/2$ to the grid to obtain $\tilde z=m+e$. Write $w=\tilde z-b$. Exact expansion yields
$$
\frac{G_f(w)-\|w\|^2}{2}
=\frac{G_f(z-b)}4+e^\top(f-z)-\|e\|^2
\ge g/4-M\|e\|-\|e\|^2 .
$$

Thus $M\varepsilon+\varepsilon^2\le g/4,\ \varepsilon\ge\|e\|$ suffices to preserve the strong guarantee. For entrywise nearest rounding to a $2^{-p}$ grid, one can take $\varepsilon=\sqrt n/2^{p+1}$. Additionally requiring $\varepsilon<\|z-b\|/2$ excludes zero motion after rounding. If the rounded vector is directly observable, the actual $\|e\|$ can be used, including any saturation error. If verification is possible only for a whole block, only that block is protected. To guarantee every sample prefix, verify each committed prefix individually or use [IntGuard](integer.py) directly.

[precision.py](precision.py) checks this criterion using rational arithmetic. $M^2$ and $g$ must be enclosed by an upper and a lower bound, respectively. It cannot turn unreliable input evidence into an exact physical bound.

**The same two-sample example.** Inputs are 100 and 101, with baseline outputs 1 and 0. With entirely unrestricted initial coefficients, eight fractional bits are required to guarantee improvement covering correction energy. If $|h|\le0.01$ is additionally known, first project onto the static line, taking $h_0=100/20201$. The real-valued improvement is at least $g=10201/20201$, and $M^2=20201(h_0+0.01)^2$. The worst-case rounding criterion gives **four fractional bits as sufficient**. The actual outputs are $(3/4,1/4)$, guaranteeing savings of at least $1/8$. Four is a sufficient bit count, not the minimum. If the physical bound is removed, for example with true $h=-2$, this pair of outputs actually causes deterioration.

```powershell
python -B -X utf8 precision.py
```
