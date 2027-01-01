# Which errors can be certified, and which can be corrected?

This note explains analytical results obtained after the independent tests were completed. The proofs do not use numerical results from either test batch. The [exact algorithm](lattice.py) and [identity checks](test_lattice.py) require only the Python standard library. A guarantee here applies to **every** true output in the specified physical set, which is stronger than average performance under a particular random distribution. We fix the available observations and allow only the input rows and baseline outputs to be used. If reliable clean labels, error bounds, or calibration information are also available, first restrict the set accordingly, then apply the results.

## 1. Two separate criteria

Write a segment of baseline outputs as $b\in\mathbb R^n$, and let the nonempty set $S$ contain the possible clean outputs. Write $C=\overline{\operatorname{conv}}S$ for its closed convex hull. Squared error is summed over the segment; RMS requires an additional division by $\sqrt n$.

$$
\underbrace{\inf_{f\in S}\|b-f\|}_{\text{minimum certifiable error}}=d(b,S),\qquad
\underbrace{\sup_z\inf_{f\in S}\{\|b-f\|^2-\|z-f\|^2\}}_{\text{maximum guaranteed improvement}}=d(b,C)^2 .
$$

For fixed $z$, the expression in braces is affine in $f$, so the infimum over $S$ equals that over $C$. Let $c=\Pi_C b$. For any $z$, the infimum is at most $\|b-c\|^2-\|z-c\|^2$. Taking $z=c$, the projection variational inequality gives an improvement of at least $\|b-c\|^2$ for every $f\in C$. This proves the result. For offline projection and maximum worst-case improvement over the convex hull of finitely many base regressors, see [the SAFER proof by Li, Zha, and Zhou](https://www.lamda.nju.edu.cn/liyf/paper/aaai17-safer-supplemental-materials.pdf). Here we use it to distinguish detection from action under a nonconvex switching model.

If $b\in C$, the worst-case improvement of any nonzero correction is strictly negative. Even with randomization, requiring nonnegative expected improvement for every $f$ implies $\mathbb E\|z-b\|^2=0$ by substitution of convex combinations. Randomly choosing a direction therefore cannot overcome this limitation.

**A three-sample counterexample.** Let $m=1$, all inputs equal 1, at most one change be allowed, and total variation be at most 2. Take $b=(0,1,0)$. At least one of the two segments must contain adjacent values 0 and 1. Its optimal constant is $1/2$, and the minimum squared error is exactly $1/2$, giving RMS of at least $1/\sqrt6=0.408248\ldots$. The midpoint of the feasible outputs $f^+=(0,2,2)$ and $f^-=(0,0,-2)$ is exactly $b$. For any $z$, averaging the improvements over these two truths yields precisely $-\|z-b\|^2$. Even after observing all three samples, not even a small improvement can be guaranteed. With identical noisy observations, the two worlds may respectively have disturbances $d-f^\pm$. This argument assumes arbitrary disturbances.

## 2. At what earliest row can the two criteria diverge?

Let $X$ comprise the rows $x_i^\top$. The initial filter taps $\theta\in\mathbb R^m$ are unrestricted. Let $D_j$ be the matrix obtained by zeroing the first $j-1$ rows of $X$, for $2\le j\le n$. Define

$$
S_{K,V}=\{X\theta+\sum_{j=2}^nD_j\Delta_j:\ \#\{j:\Delta_j\ne0\}\le K,\ \sum_j\|\Delta_j\|_2\le V\}.
$$

Let $S_{\infty,V}$ denote the set with no limit on the number of changes. For $K\ge1$,

$$
\operatorname{conv}S_{K,V}=S_{\infty,V}.
$$

The right-hand side is a linear subspace plus a compact convex set. When $V>0$, express each nonzero jump as a weight $\|\Delta_j\|/V$ times the response of a single jump at $j$ with magnitude exactly $V$. Assign the remaining weight to a static path. Each term has the same initial taps. When $V=0$, both sides equal the static subspace. If the bound $V$ is also removed, the convex hull of paths with only one switch already spans arbitrary outputs on every nonzero input row, since subtracting two adjacent suffixes isolates one row.

**Dimension proposition.** Let $P$ denote the orthogonal projection onto $\ker X^\top$, and let $r=\dim\operatorname{span}\{PD_j v:j\ge2,v\in\mathbb R^m\}\le n-\operatorname{rank}X$. If $K\ge r$, then $S_{K,V}=S_{\infty,V}$, and the two criteria coincide.

Proof. Since the initial taps are free, they can first be eliminated by projection. The projected set with unit variation is the convex hull of atoms $PD_jv$ with $\|v\|\le1$. It is centrally symmetric in its $r$-dimensional span and contains a relative neighborhood of the origin. Extend a ray through a nonzero feasible point to the boundary. A supporting hyperplane restricts that boundary point to a face of dimension at most $r-1$. Every positively weighted atom in any representation lies on that face, so Carathéodory's theorem requires at most $r$ atoms. Scale back to the original length, combine vectors at the same location, and use the free initial taps to absorb the components eliminated by projection. The origin requires no jumps. This reasoning is related to [sparse representation theorems for finite-dimensional data](https://arxiv.org/abs/1809.05045).

**The bound is attainable.** For $X$ of full column rank $m$, $n\le m+K$ guarantees that the two criteria coincide. For any $m\ge1,K\ge1$, they can diverge at $n=m+K+1$. Use a unit step input with zero initial history. The first $m$ rows are lower triangular with all entries on and below the diagonal equal to 1; every subsequent row consists entirely of ones. Set the first $m$ outputs to zero, and alternate $0,1,0,1,\ldots$ from row $m$ through the final row, for $K+2$ rows. Take $V=(K+1)/\sqrt m$. Changes of magnitude $1/\sqrt m$, parallel to the all-ones vector, reproduce the outputs exactly without a limit on the number of changes. With only $K$ changes, at least one adjacent pair in the final segment must share the same taps, so its squared error is at least $1/2$. Fitting the last pair to $1/2$ attains this lower bound. Thus the certifiable RMS is $1/\sqrt{2n}$, while the maximum guaranteed improvement is zero. This establishes the existence of an earliest example; it does not imply that every sequence of that length exhibits the separation. If the initial taps have been calibrated, the dimension proposition's assumption of free initial taps no longer holds.

## 3. Limits of zero delay and the exact sufficient delay

**Comparing two delivery constraints.** If squared error must not increase on any temporal prefix and no previous corrections have been made, the first correction at sample $t$ is possible only if $b_t$ lies outside the closed convex hull of all possible true values at that sample. This is Section 1 applied to a single coordinate. Seeing future outputs in advance does not remove this prefix constraint. Conversely, projection onto the feasible interval always permits a first correction outside that interval. If a correction has already occurred, vector-level evidence may allow additional actions. See the [sample-by-sample rule](THEORY.md).

Now instead require that the **total loss** of the complete output does not increase. Let the complete model $S$ be fixed; the design matrix may even be known in advance, and the baseline is an arbitrary real sequence. The algorithm must honor its guarantee for every baseline and true output, committing coordinate $i$ no later than when it reads $i+d$. No additional clean feedback is available. Define

$$
d_*=\min_{I\ \text{contiguous}}\{|I|-1:b_I\notin \overline{\operatorname{conv}} S_I\},
\qquad \min\emptyset=+\infty.
$$

Here $S_I$ denotes the image of the full possible set restricted to $I$. **For this baseline, the minimum lookahead in samples needed to make any guaranteed nonzero correction is exactly $d_*$.**

- Necessity. Suppose the first correction is at $i$. At most the interval $I=[i,\min(n,i+d)]$ is visible. If $b_I$ belongs to the closed convex hull above, choose a finite convex combination $g$ of complete true outputs such that $\|g_I-b_I\|$ is less than the magnitude of this correction. Keep the visible portion unchanged and fill the baseline after this interval with the suffix of $g$. Neither earlier outputs nor this action will change. Against $g$, the total baseline error in and after $I$ can be arbitrarily small, whereas the correction at $i$ is already nonzero. More precisely, take the approximation error below half the correction magnitude to make the improvement negative. Since improvement is affine in the true output, at least one genuine member must also be harmed.
- Sufficiency. Retain at most $d+1$ uncommitted samples. Find the first separable contiguous window, project it onto its closed convex hull, and commit the block at once, returning all remaining samples unchanged. At each check, one may examine all suffixes in the buffer; if none qualifies, commit only the oldest sample whose deadline has arrived. For the FIR model here, with unrestricted initial taps, a local path can be extended forward and backward with constant taps. Thus only the design within the window is needed to determine $S_I$. The guarantee applies to the entire committed block, not to each individual sample within it.

If every contiguous group of at most $m$ rows of an unrestricted static FIR is independent, then $d_*\ge m$. In general position, any sequence that cannot be fitted by a static FIR has an incompatible window of $m+1$ rows. Otherwise the overlapping $m$ rows of adjacent windows uniquely determine the same taps, making the full sequence compatible. Thus the minimum delay in this static case is exactly $m$. Under a variation budget, $m$ is only a lower bound. Long gaps between impulse excitations can make any window containing just one excitation compatible. The required delay can then be very long.

## 4. Closed-form solution for the shortest full-rank block and minimum output precision

Let $n=m+1$, with $X$ of full column rank. First allow real-valued outputs. Let $a$ span $\ker X^\top$, choosing its sign such that $q=a^\top b\ge0$. Define

$$
R=a^\top a,\qquad J=\max_{j=2,\ldots,n}\left\|\sum_{i=j}^n a_i x_i\right\|,\qquad B=q-VJ .
$$

A single jump can attain the full interval $[-VJ,VJ]$ for $a^\top f$, and the free initial taps match the other $m$ dimensions. Thus any $K\ge1$ yields the same closed slab; for the static case, take $V=0$. The **exact** minimum RMS is $B_+/\sqrt{nR}$, the optimal real-valued correction is $z=b-(B_+/R)a$, and the worst-case improvement is $B_+^2/R$. The critical allowed total variation is $q/J$; when $J=0$, directly test $q>0$ instead.

Now let $X,b$ be integers in count units, and let $a$ be an integer vector whose components have greatest common divisor 1. Specify an output grid $2^{-p}\mathbb Z$ with no additional amplitude constraint. Every correction $\delta$ that guarantees no deterioration must satisfy $X^\top\delta=0$; otherwise the initial taps can be made arbitrarily large in the opposing direction. By Bézout's identity and primitivity of $a$, $2^p\delta$ must be an integer multiple of $a$. If $B>0$, the only effective direction is $\delta=-s a$, with $s=k2^{-p}>0$, and

$$
\inf_{f\in S_{K,V}}\Delta L=2s B-s^2 R,\qquad \|\delta\|^2=s^2R.
$$

| Objective | Necessary and sufficient condition for at least one step |
|---|---|
| Strict improvement even in the worst case | $2^{p+1}B>R$ |
| Improvement at least equal to correction energy | $2^p B\ge R$ |

When $B\le0$, neither objective permits a nonzero correction. The optimal integer step count for the stronger objective is $\lfloor 2^p B/R\rfloor$, since the objective increases monotonically over the permitted range. The fractional bits are measured in the original count units and characterize output precision. If clipping, saturation, or further rounding is applied, the vector actually written must be checked again. For longer blocks, the null space may have multiple directions, so the one-dimensional result cannot be applied directly.

**A hand-calculable example.** Let $X=(100,101)^\top,b=(1,0)^\top,V=0$. This gives $a=(101,-100)$, $q=101,R=20201$, and minimum RMS $101/\sqrt{40402}\approx0.50248$. Even with both samples available in advance, integer output cannot guarantee improvement. Seven fractional bits permit strict improvement; eight are needed for the stronger objective. Using the 8-bit output $(155,100)/256$ guarantees improvement of at least $20201/65536$. This is not obtained by independently rounding the two entries of the floating-point projection.

```python
from lattice import witness
w = witness([[100], [101]], [1, 0], variation=0)
print(w.exceeds("0.5"), w.min_bits(strict_gain=True), w.min_bits())
print(w.edit(8))
```

The [implementation](lattice.py) uses integer elimination and rational back-substitution. To compare $q>\sqrt{V^2J^2}+\sqrt{nR\tau^2}$, it checks signs before squaring, requiring no floating-point approximation for the decision. Rank deficiency returns `None`, indicating that this special case does not apply. `Packet` rolls over the shortest blocks; when correction is possible it commits the entire block, otherwise releasing only the oldest sample. Set a valid per-block variation bound. If only a global bound is known, using that same bound for every block is also conservative. In the worst case, each sample requires solving afresh with $O(m^3)$ arithmetic operations; integer lengths grow with the matrix entry sizes and order, and exact division is required. This is a reference implementation explaining minimum delay and precision. It cannot be called a compact division-free LMS.

### Scope of evidence

These are derivations and identity checks, not new competitors introduced after the locked tests. `test_lattice.py` enumerates 1,800 scalar identities and 729 three-row, two-column matrices; it also checks several tap lengths, degeneracies, input prefixes, and block commitment. There are no corresponding speech gain or FPGA measurements. For related precedents and priority questions that remain to be verified, see the [literature search record](PRIOR_ART.md).
