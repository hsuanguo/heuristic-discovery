# A statistical necessary bound from ambiguity in phase and carrier

**Scope.** This bounds the average failure probability of any estimator,
including randomized estimators, under the exact population below. The
inequality is analytic. Its expectation is bounded by a simulation-based
hypothesis test. This is a confidence statement, with ordinary floating-point
and pseudorandom simulation caveats. It is distinct from deterministic
quadrature bounds.

## Signal and retained population

All angles below are in radians. The two complex exponentials have gap
d = 2π · 0.002. Their center is uniform over a band of width
W = 2π · (1/9 − 0.002), centered at the nominal carrier. The strong side is
fair, the weak magnitude is 1, and the strong magnitude β is log-uniform
from 1 to 115. The initial phases are independent uniform. Equivalently
the extrapolated phases at the midpoint of the record are independent
uniform conditional on the frequencies. Noise radius σ is log-uniform
from 0.002 to 0.1 per record. Conditional on it, noise samples are
independent and uniform by area in a complex disk of radius σ. Other
latent draws are independent. A hit means that both sorted frequency
errors are strictly less than d/2.

Give the estimator the gap. We may reveal extra information and discard
unhelpful subsets since we seek a lower bound on error. Rotate the
midpoint phasors so their sum H is positive real. For one phase sign the
weak and strong phasors are −a+is and H+a−is, where a = cos T,
s = sin T. The other sign conjugates both phasors. Restrict to

    0.50 ≤ H ≤ 114,   0 ≤ T ≤ 1.55.

Here β² = H²+2Ha+1 lies in the original range. Put p=H+a. At fixed β
the folded relative phase is π−T+asin(s/β), with derivative −H/p.
At fixed T, dβ/dH=p/β. Thus the original probability density including
both phase signs in this rectangle equals

    H / [π log(115) β²]   per dH dT.

We keep this probability mass without renormalizing. Conditional on H,T
the phase signs are fair and the common phase remains uniform.

Write ε=+1 when the weak tone is higher, and ε=−1 otherwise. Write
z_j=d(j−(N−1)/2). After removing a common constant phase and the strong
tone's carrier, one pair of alternatives has envelopes

    u_j = H + (a−is)(1−exp(i z_j))   for ε=+1,
    conjugate(u_j)                    for ε=−1.

Reveal which pair occurs, corresponding to whether the sign of the
weak phasor imaginary part agrees with ε. For the other pair, reverse
sample time and conjugate the record. This maps its envelopes to the
displayed pair, preserves the frequencies, and keeps common phase
uniform and noise unchanged in law. Thus both pairs are accounted for.
No extra factor of 1/2 should be applied for this revealed bit.

## A finite ambiguity set without discretization error

Reveal σ. For each of H and T use a separate grid with lower endpoint
H₀=0.5 or T₀=0, and steps ΔH=1.42 σ/N and ΔT=5.25 σ/(N² d).
For a coordinate X, reveal the integer quotient floor((X−X₀)/(8ΔX))
and the fractional part of (X−X₀)/ΔX. The remaining possibilities
differ by integer multiples of the step and are truncated at the
rectangle boundary. Each record has at most 8×8 candidates (H',T').
This is conditional disclosure, not an approximation of the prior by a
grid. All retained indices have the same coordinate Jacobian. The exact
relative prior weights are H'/β'², equal on both strong sides.

Do not reveal common phase or center. For each candidate and side the
likelihood is constant on a feasible polygon in these two coordinates,
zero elsewhere. We next compute its area.

## Feasible polygons

For a simulation rotate and demodulate all candidates and data by the
same common phase and true strong carrier. This is just a coordinate
choice when evaluating posterior areas. It has unit Jacobian and we
shift the assumed center prior with it. The observed samples in this
frame are u_j or its conjugate plus disk noise. If the true center offset
is o, the true side is ε, and the candidate side is ε', let b denote
candidate strong frequency minus true strong frequency. The candidate
center offset is o + b + (ε'−ε)d/2, which must lie in [−W/2,W/2].
Let α be the candidate phase offset at index zero in this frame.
The candidate noiseless sample is exp(i(α+bj)) times its envelope.

Write Y=|y_j|, R=|u'_j| and φ=arg(u'_j) for the positive-side template.
A magnitude discrepancy |Y−R|>σ makes the candidate impossible.
Otherwise the angular half-width is

    q_j = 2 asin sqrt((σ²−(Y−R)²)/(4 R Y)).

Each sample requires

    |α+bj − (arg(y_j) − ε'φ)| ≤ q_j     modulo 2π.

There is a single unwrapped representative for the intersection.
Indeed for N=37,38, real(u'_j) ≥ 0.5−sin(18.5d)>0.269, including for
the true template. Hence real(y_j)>0, the adjacent changes of arg(y_j)
are bounded by π, q_j ≤ asin(0.1/0.269)<0.39, and the adjacent changes
of φ are bounded by d/0.269<0.05 by differentiating the template.
Also |b|≤W+d<0.71. A change of winding would require a multiple of
2π no greater than 0.71+π+0.05+2·0.39, which is impossible. Choose
zero winding at index zero. The code clips the resulting rectangle in
(b,α) by the remaining 2(N−1) half-planes.

## A pointwise lower bound on error

The posterior masses are proportional to polygon areas times H'/β'².
Let D be their total, including both sides. For any cutoff t keep the
part of the negative-side polygons with b≤t and the part of the
positive-side polygons with b≥t. Any two retained frequencies from
opposite sides differ in their centers by at least d. Therefore the
success regions in the two sorted output coordinates are disjoint across
these two groups. Whatever the estimate, at least the smaller group mass
divided by D is lost. This remains true for randomized rules.

When the two sides are already separated in b take the smaller total
mass. Otherwise use the largest such lower bound from 12 bisection steps.
Any cutoff yields a valid lower bound. Even a choice of coordinates or
cutoffs made with simulation information only changes which of many
valid pointwise lower bounds on the same posterior error is used.
A zero mass numerical case returns zero. Denote the resulting fraction
by L, with 0≤L≤1/2.

## Estimating the population lower bound

Draw H log-uniform over the retained rectangle. Draw x=T/1.55 and
y=log(0.1/σ)/log(50) independently with density q(v)=1.7−1.4v
on [0,1]. Other draws are as in the original model. For each record set

    X = L H²/β² · log(114/0.5)/log(115) · 1.55/π · 1/[q(x)q(y)].

This is the exact prior-to-proposal weight times the loss bound. Only
the outer expectation uses importance weighting. The posterior polygon
weights use the original prior. The average error of every estimator is
at least E[X].

For a preselected threshold c and λ>0 with λc<1, test E[X]≤c using

    S = Σ log(1+λ(X_i−c)).

Under the null, independence gives E[exp(S)]≤1 and every factor is
positive. By Markov's inequality, the chance of S ≥ log(2000) is at
most 0.0005. Two fixed tests give simultaneous confidence at least
99.9% by a union bound. The means and conventional standard errors
are descriptive only. The product statistic controls the test.
The statement assumes ideal independent random draws and correct
numerical evaluation. The implementation has no formal interval
certificate. The two verification seeds were separate from exploration.

Since a shorter record has the same law as a prefix of a longer one,
excluding a given length excludes all smaller lengths under this model.

## Reproduce

From this directory, use a C++17 compiler on Linux.

    sha256sum -c locked.sha256
    g++ -O3 -march=native -std=c++17 -ffp-contract=off -fno-math-errno polygon.cpp -o polygon
    ./polygon 37 250000 819271375
    ./polygon 38 1600000 819271386

The plan is in plan.txt. The frozen source and plan hashes are local
integrity records without external time stamps.

For an independent geometry check, run

    g++ -O3 -ffp-contract=off -std=c++17 check.cpp -o check
    ./check

This compares 1,000 random polygons to vertical slice integration in
long double, splitting at all intersections of constraint boundaries and
integrating piecewise linear widths. It also checks the prior Jacobian
by finite differences and the endpoints of angular constraints directly
in the complex plane. See check.txt.

## Results

| N | Independent draws | Mean X | Fixed threshold | Log statistic | Decision |
|--:|--:|--:|--:|--:|---|
| 37 | 250,000 | 0.0113352966 | 0.01050 | 100.20186 | Reject |
| 38 | 1,600,000 | 0.0102659405 | 0.01002 | 61.88104 | Reject |

Both exceed the preselected cutoff 7.60090246. The N=38 result bounds
success above by 98.998% at the stated confidence, even with known
gap. Hence at least 39 samples are necessary for 99% average success.
This does not show 39 are sufficient. The mean X alone must not be
used as a confidence bound. See result37.txt and result38.txt.
