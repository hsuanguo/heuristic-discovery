# Estimation with a calibrated weak tone

The receiver must know the magnitude of the weaker received component.
Scale the entire raw IQ trace so that this magnitude equals one.
Knowing the receiver gain alone does not determine that component.
The estimator receives no true frequencies, gap, stronger side, phase
or noise radius.

## Initialization from derivatives

Use $t=2\pi(j-(N-1)/2)/N$ and frequency offsets measured in DFT bins.
Choose a common phase and carrier so the noiseless midpoint sum $A>0$
and slope $P$ are real. Let the weak coefficient be $b=s+ip$ with
$s^2+p^2=1$. For strong frequency offset $x$ and signed gap $g$,

$$
z(t)=(A-b)e^{ixt}+b e^{i(x+g)t}.
$$

The imaginary part of the derivative vanishes at zero, giving
$x=-sg/A$. With $K=-\operatorname{Re} z''(0)$,

$$
P=-gp,\qquad K=g^2s(1-s/A),
$$

$$
(K-P^2/A)s^2+P^2s-K=0,\qquad
g^2=P^2+Ks/(1-s/A).
$$

[The implementation](calibrated.cpp) fits a quadratic near the midpoint
and uses these identities for initialization. It fits the exact complex
exponential model for each possible sign of $g$, using the complex sum,
the weak phase and the two frequencies as five real parameters. Four local
least-squares updates precede reweighting with an 18th-power residual loss.

## Resolving the two alternatives

When the larger 18th-root mean residual score is less than 1.11 times
the smaller score, the solver integrates over 512 fixed scrambled Sobol
points per branch, using local Jacobian whitening. Let $E$ be the larger of
the maximum squared residual and $0.002^2$. Integrating the log-uniform
noise radius gives the likelihood factor

$$
\max(0,E^{-N}-0.1^{-2N}).
$$

The weights include baseline log-uniform amplitude and gap factors, the
coordinate transformation and an empirical $|g|^3$ multiplier. The solver
also considers nine pairs between the two solutions. It chooses the best
intermediate pair if its coverage exceeds 1.05 times the stronger branch
weight. The quadrature, weights and decision are approximate. Development
used the 200 kHz task. The algorithm does not receive that separation.
