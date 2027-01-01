# Dynamic certification under unknown switching and total variation constraints

Suppose a window contains $N$ time instants. Let $X$ contain the complete lagged rows from the $m$th through the $N$th instant, and let $y$ be the actual predictions for the same $L=N-m+1$ rows. The number of changes and total variation considered here begin at the first scored row, with unrestricted initial taps. Unlike the [post-calibration sample-by-sample model](THEORY.md), we do not use calibrated initial taps here. All deterministic methods below permit arbitrary dependence among the reference, disturbance, and predictions. Observations may participate in baseline learning, but certification itself uses only $X,y$. The ideal real-valued results do not cover floating-point rank determination errors.

## 1. At most K switches

Divide the rows into at most $K+1$ contiguous intervals, independently fitting a constant FIR to the **predictions that were actually emitted** in each interval. For a half-open interval $[i,j)$, write
$$
C(i,j)=\min_\theta\|y_{i:j}-X_{i:j}\theta\|^2.
$$
The square root of the minimum total cost over all segmentations divided by $L$ is a lower bound on true RMS, because the actual path is itself one feasible fit. If a model defect with RMS at most $\eta$ is also allowed, subtract $\eta$ from the lower bound and take the positive part. This criterion does not reveal the exact sample at which the system actually switched.

**Single switch.** [single](switches.py) computes $C(0,j)+C(j,L)$ for each $j=0,\ldots,L$, using one forward and one backward scan. Suppose the Gram matrix of the existing full-rank design is $G$, the least-squares solution is $\hat h$, and the new block of rows is $A$ with corresponding outputs $b$. The increment in minimum sum of squares is
$$
(b-A\hat h)^\top(I+A G^{-1}A^\top)^{-1}(b-A\hat h).
$$
Solve the linear system using a lower-triangular Cholesky factor; the resulting prefix sums of squares give cost increments for every split point in the block at once. For typical full-rank designs, using block length $m$ gives approximately $O(Lm^2)$. Poor excitation triggers a fallback to direct least squares. Extreme ill-conditioning can make this considerably slower. Fitting each small block independently and discarding the $K$ largest costs also gives a valid lower bound, because at most $K$ blocks contain internal switches. However, this discards the information that clean blocks share the same taps.

**Multiple switches.** [frontier.py](frontier.py) partitions possible breakpoints into disjoint integer cells $[l_i,r_i]$, including both endpoints, with 0 and $L$ each a singleton. Given cells $i,j$ containing two adjacent breakpoints, regardless of their exact locations the interval includes $[r_i,l_j)$, so $C(r_i,l_j)$ is a valid optimistic cost. If multiple breakpoints occur within the same cell, the relaxation may retain just one cell and omit charges for short internal segments. Choosing the leftmost actual breakpoint in every cell gives feasible costs $C(l_i,l_j)$. Sum the two sets of costs separately with segmented least-squares dynamic programming. This compares lower and upper bounds on distance to the model class; the latter is not an upper bound on true error.

Refine only non-singleton cells that still have a gap in the current optimistic solution. If every breakpoint on the optimal optimistic path is a singleton, the cost is attainable; otherwise at least one cell is bisected. Because integer breakpoints are finite, unlimited refinement terminates at the exact value. The locked test used an initial width of 128 and at most four refinements; every step was usable. With $s$ cells, dynamic programming takes $O(Ks^2)$ plus fitting and caching of the required distinct intervals. Prefix Gram matrices can be used for ordinary full-rank segments; other segments are fitted directly. The worst case may degenerate to a quadratic table of all individual breakpoints. Multiple-breakpoint least squares has [classical algorithms](https://www.columbia.edu/~jb3064/papers/2003_Computation_and_analysis_of_multiple_structural_changes.pdf); here it is used to compute bounds on both sides, principally to provide interruptible conservative certification.

## 2. Delayed correction when only total tap variation is constrained

Suppose $\sum_{j=2}^L\|\Delta_j\|\le V$, the initial taps are arbitrary, and the Euclidean norm of additional output defects is at most $\eta\sqrt L$. Denote the feasible set by $S$. From the [geometric criterion](BOUNDARY.md), this set is convex. Take any $a$ satisfying $X^\top a=0,\ \|a\|=1$. Define

$$
J(a)=\max_{2\le j\le L}\left\|\sum_{i=j}^L x_i a_i\right\|,\quad
\ell=[a^\top y-VJ(a)-\eta\sqrt L]_+.
$$

Every feasible clean output satisfies $a^\top f\le VJ(a)+\eta\sqrt L$, hence

$$
R_{\rm true}\ge\ell/\sqrt L,\qquad z=y-\ell a,\qquad
\|y-f\|^2-\|z-f\|^2\ge\ell^2.
$$

If $\ell=0$, simply return the original output. Orthogonality is essential: any action that fails this constraint can be defeated by sufficiently large static initial taps. The distance to a closed convex set equals the maximum linear separation over the unit ball, so the projection residual direction attains the optimal certificate. The defect allowance can be accounted for by directly subtracting $\eta$ from the zero-defect RMS distance.

[variation.py](variation.py) eliminates the static column space and starts with zero jumps. At each iteration, use the current fit residual to find a unit direction $a$. A backward scan selects the longest suffix and adds a single vector jump of magnitude $V$ at that location as a new atom. Refit the existing atoms subject to a probability-simplex constraint, removing atoms whose weights fall to zero. This is related to the [fully corrective Frank–Wolfe variant](https://proceedings.mlr.press/v28/jaggi13.html) and [vector total variation models](https://zicokolter.com/publications/wytock2014groupfusedlasso.pdf). The implementation's finite active-set elimination may return early; the guarantee does not rely on optimality of the subproblem.

Each obtained convex combination corresponds to a feasible path, whose fitting error gives an **upper bound** on distance to $S$. Each direction supplies a **lower bound** and an actionable correction. Keeping the smallest upper bound and largest lower bound is meaningful even when resources are exhausted. What is returned to the user is $z$, moved in the chosen direction by the certified length. Do not directly use an unconverged fitted path as a safe correction. Storing atoms and the design takes $O(L(m+j))$ numbers, with $j$ the number of retained atoms. An exchange requires $O(Lm)$ for suffix scanning and projection, approximately $O(Lj^2)$ for the active-set Gram matrix, and at most $j$ progressively smaller linear system solves.

**Why random switching is difficult.** If the feasible upper bound is already at most 0.05, at least one path obeying $V$ explains these outputs, and the true error is within the threshold in that world. Under a pathwise guarantee allowing arbitrary disturbances, no algorithm can certify a threshold violation on that record. Even if noisy observations are available, $d-f$ can account for them as the disturbance on that path. This does not apply to algorithms with additional reliable disturbance models or constraints on true observations. [Supplementary accounting of original records](results/accounting.json) uses only existing upper and lower bounds, and rules out 337/512 random-switch groups and 511/512 continuous-ramp groups. There remains room for improved solving in the remaining unresolved groups. This does not imply that the true channel necessarily moved very little.

**Ablation.** [delay.py](delay.py) keeps only one unit direction orthogonal to the static model per 256-row block. Let the $j$th score be $g_j$ and longest suffix be $c_j$. After joint projection take coefficients $d_j\ge0$; the corresponding support over the entire segment is $V\max_j d_j c_j$, because suffix contributions vanish across complete blocks. The coefficients can be shrunk using a common threshold. Comparison with the full window reveals the cost of retaining only one direction. Both methods may wait until the entire window ends. `CausalBlocks` can instead commit block by block; whole-window test results cannot be attributed to this class.

## 3. Statistical comparison without additional physical constraints

The original-model approach (`dynamic.py` in the full evidence package) makes high-probability inferences only under the following conditions. The system need not be static outside calibration, but the reference in **the window being tested itself** is a nondegenerate stationary Gaussian AR(1), and the entire disturbance $v$ is independent of the entire reference. The windowing schedule is fixed in advance. Unlike the preceding two sections, this method uses noisy observations. Allocate $0.05/(q(q+1))$ to report index $q$, totaling 5%. Of this, 15% is used to construct the [interval for the unknown correlation parameter](CALIBRATION.md), and the remainder is divided equally among 16 subblocks. Independence is used only for probability inference conditional on one fixed $v$; adjacent blocks need not be independent.

For each subblock, zero-extend the lagged matrix $M_v$ of the true $v$ so the projection covers every relevant reference innovation. Conditional on $v$, the direction of the true innovation vector $\xi_\rho$ is uniform, and the column space has dimension at most $m$. The squared projection fraction is stochastically dominated by $\mathrm{Beta}(m/2,(n_b-m)/2)$, where $n_b$ is the number of innovations used in the block. Taking the square root of an upper quantile, $\tau$, simultaneously gives for every filter direction $\alpha$
$$
|\xi_\rho^\top M_v\alpha|\le \tau\|\xi_\rho\|\|M_v\alpha\|.
$$
Consequently choosing $\alpha$ based on the observed $e=d-y$ does not increase risk. Since the signed version of the left side minus the right side is concave in $\rho$, being nonpositive at the true value implies being nonpositive at at least one parameter endpoint. At each endpoint, write the condition as $p^\top v\le\sqrt{v^\top Qv}$. If $p^\top e$ has not yet exceeded the right-hand side, conservatively return 0. Otherwise let $g=e-v,\ d_0=(p^\top e)^2-e^\top Q e,\ h=(pp^\top-Q)e$.

If $p^\top v\ge0$, squaring gives $d_0-2h^\top g+g^\top(pp^\top-Q)g\le0$. If $p^\top v<0$, first take a nearer point on the line segment from $e$ to $v$ at which the two sides are equal; the resulting lower bound is still valid. Substituting $C\ge\lambda_{\max}(Q)$ into the quadratic remainder involving $Q$, completing the square for any $s>0$ yields
$$
\|g\|^2\ge\frac{d_0-h^\top(sI+pp^\top)^{-1}h}{s+C}.
$$
The [implementation](stack.py) bounds $C$ using the spectral peak of the zero-padded finite convolution, and takes the larger of the resulting bound and the triangle-inequality bound. For each block it takes the smaller value across the two endpoints, then sums squared certificates over the blocks. The first complete row is skipped because the innovation requires one earlier sample; the denominator is unchanged. In the locked experiment this approach detected only 54/512, falling below the replacement threshold.

[Two-sided conditioning](folds.py) and [historical templates](history.py) rely on additional independence conditions and are diagnostics only. The former uses a clean response with finite reference memory, two-sided training, and a guard interval. Conditioning on both ends of each block, it retains the spherical component of the Gaussian bridge orthogonal to the endpoints, removes one dimension, and uses $|\rho|^{32}$ to bound leakage from the endpoints into the evaluation region. The latter requires that the past reference, observations, predictions, and the entire disturbance jointly reveal no innovation in the current window. The methods respectively weight jumps in past predictions or differences between fits from either side. The complete implementations of these two branches have not received separate formal proofs or deployment acceptance; replacing the original approach on the basis of their scores is not recommended.

## 4. Numerical issues and timing

Switch counts and variation bounds may be viewed simultaneously as functions of a user-selected budget. Users cannot treat a budget that makes them pass as an established physical fact. Turning any such result into a true judgment still requires the corresponding assumptions. Truncated singular values, cancellation in Gram matrices, and approximately orthogonal null spaces in floating-point solvers can all produce extreme counterexamples. In particular, tiny deviations from orthogonality can be amplified when the initial taps have no upper bound. Rigorous machine certificates can start with the [shortest integer-quantized block](lattice.py); the long-window algorithms in this research have undergone only real-valued derivations and double-precision tolerance checks.
