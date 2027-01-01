# How accurate can a four-form IQ magnitude estimator be?

**Evidence level** — Evaluated

## Abstract

Searching coefficients and switching angles together cut the worst
relative error from **0.522498% to 0.332090%** against the textbook rule.
An integer certificate shows this is the minimum for four fixed linear
forms on the 1/128 coefficient grid. The comparison covers every signed
12-bit input pair. The proposed rule also has higher mean bias, so it
suits a peak-error objective. All reruns are internal.

## Problem

Approximate the length of a complex sample using shifts, additions,
subtractions and comparisons. After sorting the absolute inputs into
X ≥ Y, return one of four fixed values `(aX + bY) / 128` with integer
coefficients. Keep all seven fractional bits. The [contract](CONTRACT.md)
specifies the selector, baseline, error objective and RTL requirements.

## Related Work

The reference is T.-D. Chiueh and P.-Y. Tsai, [*OFDM Baseband Receiver
Design for Wireless Communications*](https://doi.org/10.1002/9780470822500),
Wiley, 2007, equations (9.39)–(9.40) and Tables 9.5 and 9.7. The
[local implementation](src/rtl/exhaustive.cpp) switches at Y/X equal to
1/4, 1/2 and 3/4. We reimplemented the formula and measured both rules in
the same testbench. The new search allows the boundaries to move.

## Human–AI Collaboration

The project owner requested the algorithm challenge and selected this
example for publication. The AI-assisted experiment produced the search,
certificate, hardware designs and test records. The original model version
and individual design attributions were unrecorded. Codex prepared this
retrospective account, reran checks and added a Python domain check.

## Discovery Process

The [search record](results/certificate.txt) shows why rounding alone
failed. Rounding four equally spaced real-valued projections to the
coefficient grid raised peak error to 0.563109%, worse than the textbook
rule. Instead, for each trial error, the search converted eligible
coefficient pairs into angular intervals and asked whether four could
cover the first octant. Bisection yielded five tied candidates within
search precision. A signed-digit cost proxy broke the tie. Search stopped
when a separate lower bound matched the chosen rule's peak. This account
reconstructs the comparisons from the code and recorded outputs.

## Method

The proposed [combinational circuit](src/rtl/iq_mag.sv) computes

```text
X = max(abs(I), abs(Q))
Y = min(abs(I), abs(Q))
numerator = max(128X + 8Y, 124X + 33Y, 114X + 59Y, 98X + 83Y)
```

The 19-bit output represents `numerator / 128`. The three switches occur
at Y/X = 4/25, 5/13 and 2/3. Inference needs no division, learned model,
lookup table or runtime search.

**Why the peak is attainable.** On the unit circle, each active form is
positive and concave in angle, so its minimum occurs at a segment endpoint.
The [integer verifier](src/verify.py) checks every endpoint. Cauchy–Schwarz
bounds the output above by the largest coefficient norm divided by 128.
The direction (98, 83) attains that value, giving an absolute relative
error of $E_{*} = \sqrt{16493}/128 - 1$.

**Why four forms cannot do better.** For each of 11 integer witnesses
$(x,y)$, write $n=x^2+y^2$. Strict improvement requires the integer
$p=ax+by$ to satisfy

$$
(256 - \sqrt{16493})\sqrt{n} < p < \sqrt{16493}\sqrt{n}.
$$

Every pair of witness directions is nonparallel. Enumerating allowable
numerators at each pair and solving for integer coefficients finds all
153 lines meeting two or more witnesses. With the first eight witnesses
weighted 2 and the remaining three weighted 3, any one line covers at most
6 units. A line hitting one witness covers at most 3. Four lines can cover
at most 24 of the required 25 units, even with arbitrary selection and
signed coefficients. All witnesses and the peak fit the 12-bit domain.
The proof also covers real inputs in exact arithmetic.

## Experimental Setup

The [exhaustive simulation](src/rtl/exhaustive.cpp) compares six outputs
against integer references for all 16,777,216 ordered pairs, including
the origin. Any mismatch stops the run. For the 16,777,215 nonzero pairs
it computes signed relative error as estimated magnitude divided by true
magnitude minus one, with equal weight per pair. No seeds, holdout or
sampling intervals apply. The original search budget was unrecorded.

## Results

![Signed IQ magnitude error from zero to 45 degrees. The proposed rule reduces the largest absolute excursion but has greater average bias.](figures/error.svg)

*Continuous directions after sign and swap symmetry. Dots mark absolute
peaks. The shaded region is the proposed bound. Closer to zero is better.*

| Full 12-bit domain | Textbook | Proposed | Change in percentage points |
|---|---:|---:|---:|
| Peak absolute error | 0.522498% | **0.332090%** | −0.190407 |
| RMS error | 0.225242% | **0.198636%** | −0.026606 |
| Signed mean error | +0.058117% | +0.103067% | +0.044950 |

The [recorded statistics](results/exhaustive.txt) give a **36.44% relative
reduction** in peak error. Differences use unrounded values. All six RTL
outputs matched their respective references on every input.

### Post-hoc Pareto candidate for lower bias

The [original search](results/certificate.txt) also returned
`(128, 7), (124, 33), (114, 59), (98, 83)`. In a follow-up numerical
comparison we kept the maximum selector and Q7 output. Changing the first
form from `128X + 8Y` to `128X + 7Y` moves its crossover with the second
form from Y/X = 4/25 to 2/13. The original tie-break favored the frozen
design on a signed-digit cost proxy.

| Rule | Peak absolute error | RMS error | Signed mean error |
|---|---:|---:|---:|
| Frozen design, first pair (128, 8) | 0.332090182117% | 0.1986356646% | +0.1030666147% |
| Follow-up candidate, first pair (128, 7) | 0.332090182117% | 0.1985607153% | +0.0935099336% |

An [independent Python enumeration](src/check_candidate.py) evaluated all
16,777,215 nonzero ordered inputs for each rule. The candidate ties the
peak and lowers both RMS and mean bias on this distribution. Some inputs
lose accuracy. At (13, 2), signed error changes from −0.212473% to
−0.331268%. The frozen design remains the primary result. The candidate
has no RTL verification, synthesis, timing or power measurements. All
hardware results below apply only to the original comparison.

## Ablation Study

Holding each formula fixed, we varied its implementation. Direct evaluates
all four terms, hinge sums positive increments and shared reuses intermediate
expressions. [Xilinx 7-series mapping](results/xc7.json) used zero DSP48E1
cells in every case with DSP mapping disabled.

| Structure | Textbook LUTs / CARRY4 | Proposed LUTs / CARRY4 |
|---|---:|---:|
| Direct | 438 / 33 | 410 / 31 |
| Hinge | 254 / 24 | 266 / 29 |
| Shared | 253 / 44 | 261 / 43 |

The proposed direct circuit saves 28 LUTs against its counterpart. Comparing
the smallest implementations reverses the outcome, with 8 extra LUTs for
the proposed rule. LUT counts sum LUT1 through LUT6. The study does not
isolate the effects of moving thresholds and changing coefficients.

## Limitations

The proof depends on the coefficient grid, zero intercepts, four forms
and preservation of fractional bits. Real-valued projections can reach
0.241345% under a looser contract. Real IQ streams may weight angles
differently. Logic mapping leaves placement, timing, power and receiver
performance unmeasured. Adder count and mapped area have no optimality claim.

## Reproducibility

The [guide](REPRODUCTION.md) lists versions and commands. During packaging,
the Python certificate, exhaustive RTL simulation and all six synthesis
mappings matched the [preserved records](results/SHA256SUMS) byte for byte.
A [Python check](src/check_domain.py)
also recovered the reported errors by symmetry. Run
`python src/figure.py` to regenerate the plot from the two sets of
coefficients in [verify.py](src/verify.py) using the [renderer](src/figure.py).

## Conclusion

Adopt the proposed formula for the stated peak-error objective. Retain the
textbook baseline when bias or mapped area matters more. The certificate
settles the accuracy question for this class. A useful next experiment
would minimize bias under a fixed peak limit on representative IQ streams.
