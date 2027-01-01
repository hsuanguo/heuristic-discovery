# One calibration for arbitrarily many error queries

This note proves the real-valued radius used by [tube2 in closed.py](closed.py). It does not assume white, Gaussian, samplewise independent, symmetric measurement disturbances, or known disturbance variance. The crucial conditions are the distribution of the calibration reference and independence between the entire reference and the entire disturbance. The formula applies to one calibration fixed in advance. Statistical coverage is with respect to repeated sampling of the calibration reference and may be conditional on the entire disturbance sequence. It must not be interpreted as at least 95% conditional coverage after observing a particular calibration result that passes a check.

## 1. Objective and notation

The reference $u\in\mathbb R^n$ is a stationary zero-mean Gaussian AR(1) process, with unknown correlation parameter $\rho\in(-1,1)$ and unknown innovation standard deviation $\sigma>0$. Let $T_n(r)_{ij}=r^{|i-j|}/(1-r^2)$, so $u\sim N(0,\sigma^2 T_n(\rho))$. Fix $m\ge2$, $n\ge2m$, and $L=n-m+1$. Construct $X$ from the $L$ complete lagged rows of $u$, with the most recent sample first. The corresponding observation is $d=Xh+v$; the initial taps $h$ remain unchanged throughout calibration, and the entire $v$ is independent of $u$. The first $m-1$ observations are not read regardless of how they are populated. Let $X=QR$ be the thin QR factorization, $A=R^{-1}$, $c=AQ^\top d$, $r_0=d-QQ^\top d$, and $\theta=Q^\top v$. Then

$$
h=c-A\theta,\qquad v=r_0+Q\theta,\qquad \|v\|^2=\|r_0\|^2+\|\theta\|^2 .
$$

The goal is to bound $\|\theta\|$ above by $U$. By symmetry of sign, the true initial taps lie in $c+A\mathbb B_U$. When no finite bound can be given, treat the entire space as the confidence region and fall back to the baseline. All inequalities below are established at the true parameter values. Any subsequent reduction of the set must follow deterministically from the same coverage event.

## 2. Unknown AR coefficient

Let
$$
S_r=u^\top T_n(r)^{-1}u
 =\|u\|^2-2r\sum_{i=2}^n u_i u_{i-1}+r^2\sum_{i=2}^{n-1}u_i^2 .
$$
After integrating out the Gaussian radius, the direction $u/\|u\|$ has density relative to the uniform sphere
$p_r=\sqrt{1-r^2}(S_r/\|u\|^2)^{-n/2}$. This can also be checked directly from $\det T_n(r)=1/(1-r^2)$. Take the average $\bar p$ of 127 fixed densities at $j/64$, $j=-63,\ldots,63$. Under the true direction distribution, $\mathbb E_\rho(\bar p/p_\rho)=1$. Markov's inequality gives $p_\rho\ge0.2\delta\bar p$ except on an event with probability at most $0.2\delta$. Replace $\sqrt{1-\rho^2}$ on the left-hand side with 1 to obtain a wider interval defined by a quadratic inequality. See [rho_set](direction.py) for the implementation. The true $\rho$ need not lie on the discrete grid. If the interval touches an endpoint or the condition number of the design matrix exceeds $10^9$, return an uninformative result.

## 3. Gaussian direction bound without known variance

Define $M_v\in\mathbb R^{n\times m}$ such that $M_v^\top u=X^\top v$. Its columns are shifted copies of $v$ padded with zeros on either side, equivalent to `sw(pad(v,m-1),m)`. Define $W_r$ as a lower bidiagonal matrix whose first $m-1$ diagonal entries are 1, last diagonal entry is $\sqrt{1-r^2}$, and subdiagonal entries are $-r$, so $W_r W_r^\top=T_m(r)^{-1}$. Let

$$
H_r(v)=W_r^\top M_v^\top T_n(r)M_v W_r,\qquad
G=\sqrt{n/S_\rho}\,W_\rho^\top X^\top v.
$$

Conditional on $v$, $G$ is a fixed linear image of a uniform spherical direction scaled by $\sqrt n$. Replacing $\sqrt n$ by an independent $\chi_n$ radius gives $N(0,H_\rho(v))$. The squared radius has mean $n$. Applying Jensen's inequality to the squared radius, for any admissible positive $s$,
$$
\mathbb E\exp(s\|G\|^2)\le\prod_j(1-2s\lambda_j)^{-1/2},
$$
where $\lambda_j$ are the eigenvalues of $H_\rho(v)$. This conditioning step requires the true disturbance to be independent of the calibration input. One cannot replace $v$ with a residual selected from the data and then claim independence again.

If $\operatorname{tr}H\le T,\ \lambda_{\max}H\le a\le T$, monotonicity of $-\log(1-2s\lambda)/\lambda$ bounds the right-hand side by $(1-2sa)^{-T/(2a)}$. Optimizing the Chernoff bound gives
$$
\Pr\{\|G\|^2>b(T,a,x)\mid v\}\le e^{-x},\qquad
b=T y,\qquad y-1-\log y=2xa/T,\ y\ge1.
$$
Handle the zero matrix by continuity. The function is separately monotone in the two upper bounds and jointly homogeneous of degree one. Establish the event first using the true trace and largest eigenvalue, then substitute the observed upper bounds. The implementation `bern` starts the upper endpoint at $1+2\sqrt{xa/T}+2xa/T$ and retains the upper endpoint after 24 bisection iterations. Take $x=\log(1/(0.8\delta))$. Intersecting with the event in Section 2 gives a failure probability of at most $\delta$, without requiring the two events to be independent. For classical background on Gaussian quadratic forms, see [Hsu, Kakade, and Zhang](https://arxiv.org/abs/1110.2842).

Each of the first $m-1$ whitened columns corresponds to a sequence of innovations and thus contributes $\|v\|^2$ to the trace. The last corresponds to a standardized stationary AR sequence; its largest eigenvalue is at most the absolute row-sum bound $(1+|\rho|)/(1-|\rho|)$. Hence
$$
\operatorname{tr}H_\rho(v)\le \tau_\rho\|v\|^2,\qquad
\tau_r=m-1+\frac{1+|r|}{1-|r|}.
$$

From $\theta=A^\top X^\top v$, the true $\rho$ satisfies
$$
\|\theta\|^2\le k_\rho b(T,a,x),\qquad
k_\rho=(S_\rho/n)\lambda_{\max}(A^\top T_m(\rho)A).
$$
Here $T,a$ can initially take their true values. The remaining steps establish deterministic, self-consistent upper bounds.

## 4. Envelopes over the whole interval

Divide the interval from Section 2 into 6 equal subintervals in $\operatorname{atanh}$ coordinates. Let the endpoints of each be $l,h$, the midpoint be $c_0=(l+h)/2$, and $M=\max(|l|,|h|)$. $S_r$ is convex and reaches its maximum at an endpoint. The spectral density of the Toeplitz matrix $T_j(r)$ is $1/D_r(\omega)$, where $D_r=1+r^2-2r\cos\omega$. For weights $\alpha,1-\alpha$, if $r=\alpha l+(1-\alpha)h$, then

$$
\alpha D_l+(1-\alpha)D_h=D_r+\alpha(1-\alpha)(h-l)^2.
$$

Using $D_r\ge(1-M)^2$ and convexity of the reciprocal, $T_j(r)$ is bounded above in the positive semidefinite order by the convex combination of the endpoints multiplied by $1+[(h-l)/(2(1-M))]^2$. Accordingly, on this subinterval $k_\rho$ can be bounded by the larger of the two endpoint values of $S/n$, multiplied by the larger of the two endpoint eigenvalues and the inflation factor above; denote this bound by $k$. Take $\tau=m-1+(1+M)/(1-M)$.

Furthermore, for any fixed $w$,
$$
\lambda_{\max}H_r(w)\le F\lambda_{\max}H_{c_0}(w),\quad
F=\left[\max\left(\frac{1-c_0}{1-h},\frac{1+c_0}{1+l}\right)
\max\left(\frac{1-l}{1-c_0},\frac{1+h}{1+c_0}\right)\right]^2 .
$$
The reason is that the ratio of the two spectral densities is linear-fractional in $\cos\omega$, with extrema at $\pm1$. The first squared factor bounds $T_n(r)$ relative to $T_n(c_0)$. The second squared factor bounds $T_m(c_0)$ relative to $T_m(r)$. Using
$\lambda_{\max}H_r(w)=\sup_{z\ne0}(M_wz)^\top T_n(r)M_wz/(z^\top T_m(r)z)$ yields the result. This comparison applies only to the complete nonnegative quadratic form. The inflation factor cannot be applied separately to indefinite cross terms.

## 5. From unknown noise to the known residual

If $\|r_0\|>0$, let $z=\|\theta\|/\|r_0\|$ and $\hat r=r_0/\|r_0\|$. Using the trace alone gives $z^2\le a_0(1+z^2)$, with $a_0=k b(\tau,\tau,x)$. If $a_0<1$, start with $Z=\sqrt{a_0/(1-a_0)}$; otherwise take infinity. Repeat the following steps for each finite upper bound.

Let $\ell=\lambda_{\max} H_{c_0}(\hat r)$, and let $M_j$ be the symmetric cross matrix obtained by polarizing $H_{c_0}$ between $\hat r$ and the $j$th column of $Q$. Form a matrix with columns $\operatorname{vec}(M_j)$ and denote its largest singular value by $b_0$. For any $\|a\|\le Z$, $\|\sum a_j M_j\|_{\rm op}\le\|\sum a_j M_j\|_F\le b_0 Z$. Using the triangle inequality and the complete quadratic expansion as two alternative bounds, take the following for $H_\rho(v/\|r_0\|)$:

$$
T=\tau(1+Z^2),\quad
a=\min\{T,\ (\sqrt{F\ell}+\sqrt{\tau}Z)^2,\ F(\ell+2b_0 Z+\tau_{c_0}Z^2)\}.
$$

Update $Z\leftarrow\min(Z,\sqrt{k b(T,a,x)})$ for a total of 12 rounds. Provided the input upper bound is valid, every round preserves an upper bound, so there is no need to claim convergence to a fixed point. Take the largest upper bound over all subintervals and multiply by $\|r_0\|$ to obtain $U$. Only the subinterval containing the true $\rho$ must actually be valid, but we do not know which one it is. If the residual is zero and all $a_0<1$, homogeneity forces $\theta=0$. If any subinterval cannot be made finite, conservatively return an infinite radius. The cross matrices use zero-padded linear correlations and geometric tail sums; the full evidence package's `algebra.py` also computes them directly with dense matrices.

## 6. Why queries remain valid after selection

On the same event $h\in c+A\mathbb B_U$, every window, candidate, and arbitrarily many comparisons hold simultaneously. This is a samplewise consequence of set containment, requiring no independent validation labels. It does not allocate coverage probability for free to arbitrarily retrained **new calibration sets**. For repeated calibration, the total risk may be allocated in advance, for example using $\delta/[q(q+1)]$ and requiring each calibration to satisfy its corresponding reference assumptions. One cannot choose a calibration after viewing the results and still report the original coverage.

- **The calibration segment itself.** $Xh=Q(Q^\top d-\theta)$. Decompose any prediction vector $y$ into the column space of $Q$ and its orthogonal complement. Let $a=\|Q^\top(d-y)\|$, $b=\|(I-QQ^\top)y\|$. The true squared error is in $[b^2+(a-U)_+^2,b^2+(a+U)^2]$. See `Region.live`. `Region.frozen` uses $U\|A\|_{\rm op}$ to enclose the Euclidean norm of the taps, which has different units.
- **Arbitrary subsequent inputs.** For a new design $Z$, let $g=Zc-y,\ B=ZA$, $B^\top B=P\operatorname{diag}(\lambda)P^\top$, $d=P^\top B^\top g$. For $s=+1$ take $t>0$; for $s=-1$ take $t>\lambda_{\max}$. Then $\|g\|^2-s\{\sum_i d_i^2/(t+s\lambda_i)+tU^2\}$ gives a lower and upper bound, respectively, on squared error, by completing the square or Lagrangian duality. Any valid multiplier is sufficient. [Queries.rms](queries.py) bisects the multiplier; the additional `defect` is in units of RMS for the segment.
- **Which of two outputs is better?** Let $\delta=z-y$ and compute the exact support $C^*$ as in the [sample-by-sample proof](THEORY.md). The interval for $L(y,f)-L(z,f)$ has center $\delta^\top(2Zc-y-z)$ and half-width $2C^*$. `Queries.difference` returns the MSE difference after division by the number of rows. The same true system is being compared; the two individual wide intervals cannot be treated as independent. For noncontiguous subsets, preserve temporal order if the variation budget is to be used.

### Limits of applicability

If the calibration disturbance includes $0.30u_t$, there is no information basis for distinguishing "the true first tap is 0.30 greater" from "the measurement is contaminated by crosstalk". If the true response after calibration has an unmodeled long tail, a credible $D$ must be supplied in advance or a wider physical set used. Finite-sample theory does not guarantee that a new filter is more useful than an already strong baseline. Numerical singularities, extreme scales, and floating-point rounding likewise require independent safeguards.
