# Blind local integration for unresolved doublets

Build with `make all mc.so` beside the previous arc.cpp, fit.cpp, bench.py and proposed.py.
Call `diskq.estimate(y)` on a matrix of complex IQ waveforms. If the previous estimate
and diagnostics have already been computed by `stages,D=proposed.predict(y)`,
use `diskq.refine(y,stages,D)`. The procedure reuses the prior 57-point coverage
algorithm and its diagnostics. The waveform is normalized, so absolute gain is
unavailable. No gap, true center, relative phase, amplitude or noise radius is
supplied. Development focused on the 200 kHz scenario.

The estimated center uncertainty divided by the estimated frequency gap is
a useful flag for difficult signals. At 0.14 or above, or if the older grid
has no support, try a six-dimensional integration using 2,048 fixed scrambled
Sobol points mapped through normal quantiles. A local proposal perturbs center
and squared half-gap along the original curved profile. We match the even
part of the shifted original envelope at the root mean square time π/√3 and
its odd part at π√(3/5), the analogous root mean square for linear regression.
Independent perturbations add uncertainty to the two complex amplitudes.
If the newer grid has no support, the previous decision is preserved.

For a candidate with weak amplitude w, the exceedance of its maximum absolute
residual over 0.1w rules it out. The implementation also screens candidates
with the fitted noise radius and amplitude bounds. For retained candidates
r is the larger of the maximum absolute residual and 0.002w. The disk residual
factor uses r raised to −2N times a temperature exponent of 0.85. This is a
heuristic approximation to integrating an unknown log-uniform disk radius.
For example, the correction term from the upper limit 0.1w is omitted.
The normal proposal density, the transformed amplitude factor and a data-dependent
half-gap power also enter the weight. The power increases with relative center
uncertainty. These choices were explored on simulated development records.
Ultimately the previous rectangle-coverage decision converts weighted candidate
parameters into two reported frequencies. This is an approximate decision rule,
with no claim of posterior calibration or of optimality.
