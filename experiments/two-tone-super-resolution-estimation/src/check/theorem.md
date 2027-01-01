# An upper bound on the joint hit rate for a single normalized two-tone waveform

This note constructs an upper bound using finite-candidate auxiliary observations. The derivation assumes real arithmetic. The accompanying program estimates the expectation of this upper bound in floating-point arithmetic and reports a one-sided statistical confidence bound. It is not a machine-verified proof of a real-arithmetic inequality.

## 1. Problem and linear constraint

Let $y_j=a_-e^{it_j(c-h)}+a_+e^{it_j(c+h)}+n_j$, $t_j=(2j-9)/9$, $j=0,\ldots,9$. Write $d=2h$; the two positions are in $[-H,H]$, $H=\pi/2$. The weaker of the true complex amplitudes has magnitude fixed to one. The strong-to-weak ratio is log-uniform on 1–115, the stronger tone is equally likely to be on either side, and the two initial phases are independent and uniform. Conditional on d, the center is uniform on the valid interval. Each noise sample is independently uniform within a complex disk of radius $\sigma$, where $\sigma$ is drawn independently for each record from a log-uniform distribution on [0.002,0.1]. The gap is independent of the other random variables above except for the center.

A decision may observe only one $Y=y/\|y\|_2$ and must use the same rule. All distributions may be known in advance, including the test gap ranges and mixture proportions. No group label, amplitude calibration, other waveform, or random seed is provided. Match each output in ascending order; a hit requires both absolute position errors to be strictly below $d/2$. The result also applies to randomized estimators, since conditional averaging cannot exceed the best deterministic decision. Algorithms that can read $\|y\|_2$ are outside the scope of this note.

Let A, B, and C denote the hit rates for the original range [0.075,1.65], the small-gap range [0.03,0.075], and the broad range [0.01,1.65], respectively, each with a log-uniform gap distribution within its range. Choose

$$
Z=2.025\ln22+1.425\ln2.5+.975\ln165,\quad
S=(2.025\ln22\,A+1.425\ln2.5\,B+.975\ln165\,C)/Z .
$$

This is equivalent to assigning density multipliers 3, 2.4, and 0.975 to the three disjoint log-gap segments [0.075,1.65], [0.03,0.075], and [0.01,0.03], respectively. Denote these piecewise multipliers by $q(d)$. If A, B, and C reach at least 84%, 35%, and 61%, respectively, then necessarily $S\ge0.69770905446$. This is only a necessary condition. The three coefficients were fixed before running this batch of new simulations.

## 2. Conditional distribution

Divide both complex amplitudes by the original waveform norm and continue to denote them by $a_-,a_+$. Define $w=\min|a_\pm|$, $L=\max(0.002w,\max_j|Y_j-\hat Y_j|)$, $U=0.1w$, where $\hat Y$ is the noise-free waveform synthesized from the candidate parameters at the normalized scale. Relative to $dc\,d\log d\,d^2a_-\,d^2a_+$, the unnormalized conditional density is

$$
\frac{q(d)}{(H-h)|a_-|^2 |a_+|^2}
\,\mathbf1_{L<U}\,(L^{-20}-U^{-20}).
$$

The positions must be valid, the amplitude ratio must not exceed 115, and d must lie in the broad range. All equalities omit positive factors independent of the candidate. The explanation is as follows.

- For the original 20 real dimensions, write $y=RY$. The radial factor is $R^{19}dR$. Expressing the original disk radius as $Rr$, the likelihood contributes $(Rr)^{-20}$. This turns the measure of R into $d\log R$. Because the absolute weaker-tone amplitude is fixed, $w=1/R$. Scale, amplitude ratio, and the two phases together produce the two squared-magnitude denominators in the complex plane. No additional improper scale prior is assumed here.
- Conditional on the two tones, the disk-radius integral is $\int_L^U r^{-20}\,d\log r$. The likelihood is zero when the lower limit is not below the upper limit.

## 3. Giving the estimator additional information

Let $u=4\sin^2(h/9)$. For each Y, first construct a piecewise c grid based on the single-tone position. For each representative center, construct a u grid based on the profile optimum, local width, and single-tone position. Interpolation within each cell is linear. The grid depends only on Y and previously revealed coordinates. For the cell containing the truth, reveal to the auxiliary estimator the fractional position of c in its cell and the fractional position of u in its cell, minus the center-cell index times 0.6180339887498949 modulo one. Do not reveal which cell it is. Thus each cell can recover a candidate point from these two fractional positions; for vertical recovery, add back the shift of the current row and reduce modulo one. Interpolate the center first and then generate the corresponding u grid; the variable transformation is triangular and its Jacobian is the product of the two cell widths. The log-gap transformation introduces an additional factor $\tan(h/9)/[u(h/9)]$, omitting common constants. Removing grid points with excessive residuals does not change the direction of the bound. If the truth falls in a nonretained region, reveal the truth directly and give a score of 1. In retained regions, normalize only over retained candidates.

For fixed candidate frequencies, let $x=a_++a_-$ and $b=a_+-a_-$. After removing the center rotation, represent the model using the two orthogonal columns $\cos(t_jh)$ and $i\sin(t_jh)$. Write the least-squares solution as $\hat x,\hat b$, and the residual sum of squares as E, using the numerical safeguards implemented in the code. Let the squared column norms be $D_0,D_1$. Set

$$
x=\hat x+\sqrt{E/D_0}\,\delta_0,\qquad
b=\hat b+\sqrt{E/D_1}\,\delta_1 .
$$

The complex-amplitude whitening Jacobian is proportional to $E^2/G$, where $G=4D_0D_1/100$. Define $M=|\delta_0|^2+|\delta_1|^2$ and transform the amplitudes into four coordinates in the unit cube:

$$
v=[1-(1+M/0.6)^{-4}]^2,\quad |\delta_0|^2/M,\quad
\arg\delta_0/(2\pi)\bmod1,\quad \arg\delta_1/(2\pi)\bmod1 .
$$

The four-dimensional polar volume contains $M\,dM$; after the change of variables multiply by $z^9/(1+z+z^2+z^3)$, where $z=1+M/0.6$. This corresponds to radial in limits.cpp. E, 0.6, and the proposal density affect only the coordinate choice; the transformation factor is restored when computing weights.

Assign each discrete frequency-grid point positive proposal mass $p_i$ determined by Y, the revealed offsets, and the grid point, and construct cumulative-distribution intervals. Introduce an independent uniform auxiliary variable for the true grid point and sample a continuous coordinate in its interval. The conditional density must therefore also be divided by $p_i$. Only relative mass is needed for intermediate calculations. This yields a point $V$ on a five-dimensional torus and density $f(V)$. The code uses the true disk likelihood determined by $L$ and $U$ for each term. Kurtosis and residual proxies used to build the proposal cancel out in the weights.

Let $K=262144$. Choose an integer vector g whose first component is 1 and whose other four components are fixed. Reveal only the unordered set

$$
\mathcal O(V)=\{(V+jg/K)\bmod1: j=0,\ldots,K-1\}.
$$

Do not reveal the true grid point, true amplitudes, auxiliary variable, true-point index, or sampling stratum. The set is the same starting from any of its members and all translations have unit Jacobian. Thus, conditional on the set, the probability that point j is the truth is proportional to $f(V_j)$. The implementation sorts the set by its first component. For multiple amplitude configurations at the same frequency-grid point, add their weights. This step is an exact conditioning principle on a finite set, not a claim that a grid approximation to a continuous integral is itself an upper bound. Any K gives an upper bound. A small K reveals too much information and makes the bound looser.

## 4. Maximum coverage

A prediction pair that hits candidate $(c,h)$ lies in the rectangle $(c-2h,c)\times(c,c+2h)$. Taking closed intervals relaxes the hit condition. For closed rectangles with nonnegative weights, maximum overlap is always attained at some left boundary and some lower boundary. overlap.hpp sweeps along the horizontal axis and uses a segment tree to maintain interval additions and the global maximum on the vertical axis. When horizontal coordinates are equal, retain old terms at their right boundaries before adding new terms. When converting weights to fixed point, round each term upward. Dividing the maximum mass by the total mass gives the score J.

A decision observing only Y can still execute its original rule after receiving extra information. Therefore, for any original decision, $S\le E[J]$. This is a joint constraint on the stated mixture rate; the mean J of each of the three strata must not be interpreted as an upper bound for that stratum alone. The auxiliary solution uses truth information and must not be included in comparisons as a deployable algorithm.

## 5. First-stage statistical bound

The sample counts for the three disjoint intervals are 27,300, 8,100, and 4,600, with target mixture weights $p=(3\ln22,2.4\ln2.5,0.975\ln3)/Z$. Only the outer samples are independent; points within an orbit must not be counted as independent samples.

Use an auxiliary quantity to reduce variance. For the true latent variables, define $R_* = L/w=\max(.002,\sigma V)$. The distribution function of the maximum magnitude V of ten independent uniform unit-disk random variables is $x^{20}$. Therefore, if $.002 < x < .1$,

$$
P(R_*<x)=\frac{\log(x/.002)+(1-(x/.1)^{20})/20}{\log 50}.
$$

Take the value to be 0 at and below the lower endpoint, and 1 at and above the upper endpoint. Let $I_a=1[d^2>aR_*]$, $P_a=1[|\sin(\arg a_+-\arg a_-)|<a]$, and $Q=1[\max|a_\pm|/w<3]$. The auxiliary quantity is

$$
\begin{aligned}
F={}&.18I_1+.22I_4+.21I_{16}+.09\,1[d>.2]-.14P_{.25}\\
 &+.08(I_{.5}+I_1+I_2)-.05I_8-.19I_{16}\\
 &-.1P_{.5}(I_{.5}-I_8)+.1P_{.25}I_{16}+.05Q(1-I_8).
\end{aligned}
$$

The amplitude ratio and phase difference are independent of the gap and relative noise, so $E[P_a]=2\arcsin(a)/\pi$ and $E[Q]=\log(3)/\log(115)$. Integrating the above distribution function over $\log d$ gives $E[I_a]$ for each stratum; see the exact function in summarize.py. The population mean is $\mu=0.3790593348710$. The auxiliary coefficients were designed using prior-round data and fixed before this round's first batch was sampled.

Compute the conditional expectation of $F$ over the first-stage orbit, denoted $C_*$. By the law of total expectation, $E[C_*]=\mu$. If the truth cannot be retained or the computation fails, set $J=1,C_*=-.24$. This is conservative because $F\ge-.24$. Define $M=E[J-C_*]+\mu$; then $M\ge E[J]$, where the right-hand side is the expectation of the ideal decision giving every failure a full score.

Let $N_1=40000$, with n records in stratum h, and define $X_i=N_1 p_h(J_i-C_{*,i})/n$. The first-stage sample mean plus $\mu$ estimates M. For candidate upper limit m, construct

$$
D_1(m)=\prod_i [1+.15(m-\mu-X_i)] .
$$

All factors are nonnegative over the range used. Independence and $1+x\le \exp x$ give $E[D_1(m)]\le \exp(6000(m-M))$. If the true $S\ge m$, this expectation is at most one. Solving $D_1(m)=20$ gives the first-stage one-sided 95% upper bound. This statistic makes inference about one common population upper bound, without testing each estimator separately. The sampling interval frequencies and evaluation definition must match the theoretical setup.

## 6. Combining four sets into one

Given Y, write the coordinates from Section 3 as $U=(f_c,f_u,V_0,V_1,V_2,V_3,V_4)$. The coordinates are real numbers modulo one and $f_u$ is the remainder after the row shift. The first stage reveals the unordered set generated from U by K cyclic shifts in the last five dimensions. The second stage introduces another translation of order four,

$$
b=(1,3,0,1,2,3,1)/4.
$$

The first coordinate takes four distinct values over the four translations. Thus the larger set contains exactly four disjoint smaller sets, with 1,048,576 total candidates. Revealing only the larger set does not identify which smaller set contains the truth. Because less conditional information is available than before, the population hit rate of the best auxiliary estimator cannot increase. The center and gap within-cell remainders also change, so reconstruct the grid for each group. All integration transformations remain unchanged.

Let the sum of unnormalized candidate masses within small set i be $m_i$, the maximum mass covered by one prediction be $h_i$, and the maximum coverage mass for the union be h. To compare mass across different grids, restore each proposal distribution's total mass, called total in the program. The first-stage normalization was within a single grid, so this factor was unnecessary there. The remaining omitted constants (including the eighth power of the optimal residual) depend only on Y.

Conditional on the large set, the difference between the expected first-stage optimal score and the second-stage optimal score is

$$
G=\frac{\sum_i h_i-h}{\sum_i m_i}\ge0 .
$$

The inequality follows from subadditivity of the maximum. The small sets and combined set use the same closed-rectangle rule. If reconstruction fails, set G to zero. The numerical implementation also subtracts $10^{-9}$ from G and clips to nonnegative values as a rounding buffer. In exact arithmetic this operation and the previous failure replacement can only relax the upper bound. Denote the expectation of the conservative correction actually used by $\Delta$. Then $S\le M-\Delta$ for any compliant estimator. This step only corrects the upper bound; it does not improve the score of any evaluated algorithm.

## 7. Additional experiment and joint confidence

After the initial batch results were known, the above extension was selected; 4,000 additional waveforms were then generated using fully independent seeds. The three stratum counts were 2,400, 1,000, and 600. Let $N_2=4000$, let the sample count for the current stratum be $n'_h$, and define $Y_j=N_2 p_h G_j/n'_h$. Here $Y_j$ is used only for the statistical test. Since $Y_j\ge0$, define

$$
D_2=\prod_j (1+1.5\,Y_j).
$$

Conditional on the first batch, the extension is fixed and the new samples are independent, so $E[D_2\mid\mathrm{first}]\le\exp(6000\Delta)$. If $S\ge m$, regardless of the first-batch data, the allowed correction satisfies $\Delta\le M-m$. Combining the two inequalities gives

$$
E[D_1(m)D_2]\le \exp(6000(M-m)) E[D_1(m)]\le1.
$$

By Markov's inequality, solving $\log D_1(m)+\log D_2=\log20$ gives the joint one-sided 95% upper limit. The joint test was specified after the second-stage task started but before the second batch scores were read. The first-stage .15 factor remains unchanged; no retroactive tuning is needed. The first-stage and joint upper limits are two checkpoints; the main conclusion uses only the joint upper limit. No uniform guarantee is provided for an unlimited number of repeated attempts.

Separately retain the originally specified sensitivity analysis. Using the first-stage statistic, take a 95.5% upper limit. Using $\prod_j[1+16(Y_j-m)]$, take a one-sided 99.5% lower limit for $\Delta$, restricting $0\le m<1/16$ and using zero when no positive value can be excluded. Subtract the latter from the former and use the union bound as a comparison. Both definitions are reported in full; neither is selected based on a more favorable number.

## 8. Scope

The code uses double precision under the specified sampling distributions and normalized-input definition. Inter-stratum weights, control-quantity expectations, and the computational implementation must be correct. Integer coverage tests, sample replay, integration checks, and tests starting from another small set can expose implementation errors but cannot certify every floating-point operation. The statistical upper limit must not be read as a strict mathematical impossibility proof or as achievable performance, and the conclusion must not be extrapolated to amplitude calibration, joint decisions over multiple observations, or other noise priors.
