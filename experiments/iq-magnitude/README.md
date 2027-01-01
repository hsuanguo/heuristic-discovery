# Multiplier-free IQ magnitude

**Evidence level** — Evaluated

How accurately can four fixed linear forms approximate the length of an
IQ sample? With seven fractional bits, the proposed formula cuts peak
relative error from **0.522498% to 0.332090%**. An integer certificate
rules out any smaller peak in this class. Mean bias increased, and the
smallest mapped implementation used eight more LUTs than the baseline.

[Report](REPORT.md) · [Contract](CONTRACT.md) · [Reproduction guide](REPRODUCTION.md)

The [follow-up comparison](REPORT.md#post-hoc-pareto-candidate-for-lower-bias)
identifies an alternative with the same peak and lower RMS and mean bias
on this domain. It has only been tested numerically.

## Try it

From this directory, run `python src/verify.py` with Python 3.10+ to search
for coefficients and check the [certificate](results/certificate.txt).
Run `python src/check_domain.py` to cross-check the recorded 12-bit errors.
Both commands use only the standard library.

The original human–AI experiment includes [SystemVerilog](src/rtl/iq_mag.sv),
[exhaustive simulation](results/exhaustive.txt) and [Xilinx 7-series
mapping counts](results/xc7.json). The report credits the textbook
baseline and documents the retrospective packaging by Codex.
