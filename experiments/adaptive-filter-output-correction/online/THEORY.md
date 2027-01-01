# Every committed output carries a cumulative improvement lower bound

This note defines the [sample-by-sample program](prefix.py) and [JavaScript implementation of the same algorithm](prefix.mjs). "Every" refers to the entire prefix from the current initialization to the current instant. It does not guarantee an improvement for an individual sample or an interval starting at an arbitrary point. The mathematical guarantees here hold in a real-valued model. The [integer version](integer.py) makes exact comparisons against the installed integer enclosure. [The origin of the assumptions](CALIBRATION.md) and [when correction is fundamentally impossible](BOUNDARY.md) are discussed separately.

## 1. What must be known

$x_t$ is an FIR input row with the most recent sample first. $b_t$ is the prediction made by an independent baseline before the current noisy target $d_t$ arrives. After calibration we have a center $c$, matrix $A$, and radius $U$, with the true initial taps belonging to $c+A\theta,\ \|\theta\|_2\le U$. The new stage's true clean outputs satisfy

$$
f_i=x_i^\top\left(c+A\theta+\sum_{j=1}^i\Delta_j\right)+r_i,\quad
\sum_{j=1}^t\|\Delta_j\|\le V,\quad
\|r_{1:t}\|\le D .
$$

$V$ includes drift between the end of calibration and the start of operation, expressed in the Euclidean norm of the tap vector. $D$ bounds the Euclidean norm of the extra clean output over the **entire segment**; if each sample error is at most $\eta$ over at most $T$ samples, one can conservatively use $D=\eta\sqrt T$. It is unrelated to measurement noise. The code parameters are `variation` and `energy`; the latter takes a Euclidean norm bound, not the sum of squares itself. Fixed $V,D$ must cover every prefix to be protected. Once the declared time span is exceeded, valid budgets must be recalculated or only the original baseline returned; guarantees cannot be retroactively assigned to delivered segments.

The corrector observes only $x_t,b_t$ and the optional proposal $s_t$, which defaults to $s_t=x_t^\top c$. The proposal may be very poor. The baseline continues updating according to its own prediction error $d_t-b_t$; the comparison must not silently feed the corrected result back to it. The prediction layer can be placed after LMS, NLMS, and other algorithms. The online result does not require post-calibration independence between reference and measurement disturbance, or knowledge of measurement noise variance.

## 2. One certificate proves both that the original output was wrong and that it was improved

Let $z_i=b_i+\delta_i$ be the actual committed value. Define prefix quantities

$$
p_t=\sum_{i\le t}x_i\delta_i,\quad p_0=0,\quad
E_t=\sum_{i\le t}\delta_i^2,\quad H_t=\sum_{i\le t}\delta_i(x_i^\top c-z_i).
$$

Write $J_t=\max_{0\le k<t}\|p_t-p_k\|_2$. The support function of the possible set above has the exact expression

$$
C_t^*=U\|A^\top p_t\|+V J_t+D\sqrt{E_t}.
$$

Simply exchange the order of summation. The initial-tap term is $\theta^\top A^\top p_t$, the coefficient for the $j$th jump is $p_t-p_{j-1}$, and the additional error term is $\delta^\top r$. Apply Cauchy–Schwarz and the total budget constraints to each. Conversely, the worst value is attained simultaneously by choosing the worst initial direction, concentrating all variation at the longest suffix, and taking the additional error opposite to the correction vector. If $(V,D)$ only provide a coarse outer enclosure for the true set, this remains the exact worst value for the enclosure itself.

Every candidate action satisfies the identity

$$
G_t(f)=\sum_{i\le t}[(b_i-f_i)^2-(z_i-f_i)^2]
      =E_t+2H_t+2\sum_{i\le t}\delta_i(f_i-x_i^\top c).
$$

Thus for the exact model, $\inf_f G_t(f)=E_t+2(H_t-C_t^*)$. With any computed upper enclosure $C_t\ge C_t^*$, it suffices to check before committing:

$$
\boxed{H_t\ge C_t}
\quad\Longrightarrow\quad
G_t(f)\ge \underline G_t=E_t+2(H_t-C_t)\ge E_t.
$$

Since $\delta^\top(f-b)\ge E_t+H_t-C_t$, another application of Cauchy–Schwarz gives a lower bound on the original output's true RMS:

$$
\boxed{\frac{\|b-f\|}{\sqrt t}\ \ge\
\frac{[E_t+H_t-C_t]_+}{\sqrt{t E_t}}}\quad(E_t>0).
$$

Report 0 for $E_t=0$. Subtracting $\sqrt{E_t/t}$ from the right-hand side and taking the positive part similarly yields a lower bound on the corrected RMS. Taking no action does not imply that the outputs already match.

## 3. Retaining only coordinatewise prefix extrema

For each tap $j$, retain the minimum and maximum of the corresponding components of $p_0,\ldots,p_{t-1}$, denoted by $l_j,h_j$. Use

$$
B_t^2=\sum_j\max\{p_{t,j}-l_j,h_j-p_{t,j}\}^2,\quad
C_t=U\|A^\top p_t\|+V B_t+D\sqrt{E_t}
$$

in place of the exact maximum suffix length. Every previous point is in the box, hence $B_t\ge J_t$. Including the current point in the extrema does not alter this value. The farthest components can occur at different times, so the bound may be conservative. For $V=0$, this approximation incurs no penalty.

At each sample, choose the largest feasible move along $\delta=\lambda(s_t-b_t)$, $0\le\lambda\le1$. As a function of $\delta$, $H_t$ is a concave quadratic, while $\|A^\top p_t\|,B_t,\sqrt{E_t}$ are convex, so the feasible set is an interval. $\delta=0$ retains the previous feasible state. First test the endpoint, then if necessary bisect 14 times, retaining the left endpoint that passes. For ideal real-valued checks the discretization error is at most $2^{-14}|s_t-b_t|$. The implementation also reserves a margin of $2\times10^{-13}(|H|+E+C)$ and reevaluates already rounded actions using $z_t-b_t$. If no valid value is found, it returns $b_t$. This margin is numerical protection only and cannot substitute for interval arithmetic. Unrepresentable and nonfinite inputs raise exceptions; deployment should bypass on failure. If the true channel changes while inputs remain finite, the program itself may not detect the change.

**A hand-calculable distinction.** Let $x_i=1,h\in[-1,1],b=(2,-0.5)$, with proposal 0. The ideal rule first commits 1, then 0. Pointwise projection would leave the second value unchanged. If true $h=-0.5$, the second sample does incur 0.25 more loss, but the first saved 4, giving total savings of 3.75. Over all $h$, the worst savings are 2.25, attained at $h=1$, exceeding $E_2=1.25$. Conversely, if the baseline is inside the interval at every sample and no prior modifications have occurred, the rule cannot start. This is an information limit; see the [minimum delay theorem](BOUNDARY.md).

## 4. Determining how much additional variation can be tolerated

For the realized output trajectory with $B_t>0$, a sufficient variation bound preserving the condition of no increase in total loss on this prefix is

$$
V^{\rm safe}_t=V+\frac{\underline G_t}{2 B_t}.
$$

Take the running minimum to cover all committed prefixes. For the stronger guarantee $G_t\ge E_t$, replace the numerator with $\underline G_t-E_t$. If $B_t=0$, this term imposes no restriction. Using $J_t$ instead of $B_t$ with exact support gives the precise critical value for the current enclosure. This measures tolerance, not how much the actual path moved. `allowed_variation` is the first kind of sufficient bound for a single prefix. `error_lower(variation=..., energy=...)` can query lower bounds under arbitrary budgets on the same realized trajectory, but cannot establish that those budgets were actually met.

## 5. What can be promised outside the model?

Let $d_{\mathcal F}=\operatorname{dist}(f,\mathcal F)$, where $\mathcal F$ is the declared clean-output set for this prefix. Replace the true output with the nearest feasible output and apply Cauchy–Schwarz again:

$$
L(z,f)-L(b,f)\le -E_t+2\sqrt{E_t}\,d_{\mathcal F}
=d_{\mathcal F}^2-(\sqrt{E_t}-d_{\mathcal F})^2
\le d_{\mathcal F}^2\le\|Xc-f\|^2 .
$$

$L$ is the sum of squared errors. The rightmost term can also be enormous. Another more practical option is to [limit each move](cap.py) to $a$. By the triangle inequality, the corrected RMS in any subinterval $I$ exceeds the baseline RMS by at most $a$. Even if variation is incorrectly reported as 0, this **absolute amplitude** constraint still holds. It cannot limit loss in decibels, especially when baseline error approaches zero. It does not restore the in-model improvement guarantee.

## 6. Another enclosure for the integer implementation

The [integer version](integer.py) installs constants $S=2^B,T=2^P,\rho'=r/T$. $W$ is a lower bidiagonal matrix with its first $m-1$ diagonal elements equal to 1, the last equal to $\sqrt{1-{\rho'}^2}$, and subdiagonal equal to $-\rho'$. Given integer center $c_0$ and integer radius $k$, assume $\|W^{-1}(h-c_0/S)\|\le k/S$. The optional total variation bound is $v/S$, measured in **the same transformed norm** $\|W^{-1}\Delta\|$; the floating-point version's Euclidean $V$ cannot be substituted directly. The current integer version has no separate $D$ term.

Installation function `enclose` converts the **input binary floating-point numbers** to exact rational values, using $M=(WW^\top)^{-1}$ to round the center error $\|c-c_0/S\|_M$ and $U\|W^{-1}A\|$ outward separately. The latter is bounded above by $\|(A^\top M A)^j\|_\infty^{1/(2j)}$, with default $j=2$. This containment relation is valid for the input floating-point ellipsoid; it does not eliminate numerical error in the statistical calibration itself.

Maintain $H'=S H_t,\ N=T^2\|W^\top p_t\|^2$ online, along with the historical $N_{\max}$. The final term of $N$ is $(T^2-r^2)p_{t,m}^2$; the others are $(Tp_{t,j}-rp_{t,j+1})^2$. Bound jump support by the sum of endpoint lengths. The required checks are simply

$$
H'\ge0,\qquad (T H')^2\ge(\sqrt{a}+\sqrt{b})^2,\quad
a=(k+v)^2 N,\quad b=v^2\max(N_{\max},N).
$$

It suffices to check $s=(T H')^2-a-b\ge0$ and $s^2\ge4ab$. Inner products and norms are computed in advance, and each trial updates only quadratic polynomials. Integer bisection selects the farthest feasible grid point. There is no general division or square root online; each sample requires $O(m+\text{input bit width})$ integer operations. Accumulators grow wider over time, and the product widths and bit operation counts cannot be neglected. Python arbitrary-precision integers are used here; initial calibration and comparative learners still use floating point.

## 7. Cost and deployment constraints

The floating-point version computes $A^\top x_t$ at each sample, generally $O(m^2)$, followed by $O(m)$ per iteration. Its state occupies $O(m^2)$ space and does not grow over time. Each JavaScript instance stores one block of $m^2$ and eight blocks of $m$ Float64Array values, totaling 10,240 bytes for $m=32$, plus scalar and engine overhead. When sharing among multiple algorithms, each instance copies its own data by default. The system must first complete a calibration and then maintain baseline state separately. Faster convergence of the original LMS weights has not been proved, and the stability of the feedback loop has not been changed.
