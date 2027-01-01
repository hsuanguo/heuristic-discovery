# Quick start

Start with the minimal example, then decide whether to use your own data. Run all scripts in this directory. The core requires only Python 3.10 or later and NumPy; `lattice.py` and `integer.py` require only the standard library. Node.js can independently execute `demo.mjs` and the floating-point sample-by-sample implementation.

```powershell
python -B -X utf8 demo.py
python -B -X utf8 test_lattice.py
python -B -X utf8 precision.py
node demo.mjs
```

The three-sample counterexample should have RMS 0.408248. The sample-by-sample example should return approximately 1.000122 and 0, with a guaranteed final saving of approximately 2.25 or more. The two precision thresholds are 7 and 8 fractional bits. `test_lattice.py` checks 1,800 scalar cases and 729 matrices. The [bounded-input example](PRECISION.md) gives another rounding criterion that passes for the same two samples. None of these requires external audio.

## Choosing an entry point

| Available information | Question answered | Implementation |
|---|---|---|
| Noisy observations and reference only, without credible physical bounds | This study found no generally reliable alternative with sufficient detection power; retain the baseline | [Why](BOUNDARY.md) |
| At most one switch, unknown initial channel | The minimum RMS of the actual prediction that the model cannot explain | [switches.py](switches.py) |
| A credible upper bound on total tap variation, with buffering permitted | Correction and lower bound for the complete block | [variation.py](variation.py) |
| A reliable physical set or independent reference calibration | Real-time correction and cumulative guarantee for each sample | [prefix.py](prefix.py), [prefix.mjs](prefix.mjs) |
| Identical input/output count units, with calibration | Gating without online general-purpose division | [integer.py](integer.py) |
| Integer input/output, unconstrained initial parameters | Precision threshold and exact block correction for the shortest redundant block | [lattice.py](lattice.py) |

## A function for stream integration

Here `cal_u, cal_d` are the one-dimensional reference and noisy observation in independent calibration. The reference must satisfy the [calibration assumptions](CALIBRATION.md). `samples` provides pairs `(u, baseline)` in sequence; the external baseline must independently update using its original prediction errors. `variation` and `defect_norm` are **given upper bounds** on the subsequent total tap variation and the L2 norm of additional clean-response defects. Do not set them to zero without justification.

```python
import numpy as np
from closed import tube2
from cap import Limited

def protect(cal_u, cal_d, samples, variation, defect_norm, m=32, contiguous=True):
    if variation is None or defect_norm is None:
        for _, b in samples:
            yield b, 0.0, 0.0
        return
    model = tube2(cal_u, cal_d, m, 0.05)
    if model is None or not np.isfinite(model.radius):
        for _, b in samples:
            yield b, 0.0, 0.0
        return
    g = Limited.from_region(model, variation=variation,
                            energy=defect_norm, limit=0.05)
    x = np.zeros(m)
    if contiguous:
        x[:-1] = np.asarray(cal_u)[-1:-m:-1]
    for u, b in samples:
        x[1:] = x[:-1]
        x[0] = u
        z = g.row(x, b)
        yield z, g.error_lower(), g.gain_lower
```

The example returns the corrected output at each sample, a cumulative RMS lower bound for the baseline, and a cumulative squared-error improvement lower bound. Beyond the model, clipping only limits the correction magnitude in the accounting units. For non-contiguous streams with genuinely zero input history, use `contiguous=False`. If a different history is available, pass the actual lagged row to `row`. The original reference and loaded observations must use the same measurement system. If parameters become invalid or numerical abnormalities occur, bypass the correction and mark the segment as unguaranteed; do not append restarted values to the old guarantee. Never feed the corrected prediction into the original baseline and then claim comparison against an unmodified baseline.

If a deterministic physical ellipsoid is already available, use `PrefixGuard(c, A, U, variation=V, energy=D)` directly. The JS equivalent is `new PrefixGuard(c, A, U, {variation: V, energy: D})`; matrices are two-dimensional row-major arrays or flattened vectors. With no prior history, call `step(u,b)` each sample; otherwise call `row(x,b)`. In JS, `errorLower` and `gainLower` are properties. As in Python, `A` takes $R^{-1}$ without prior transposition.

## No calibration, but delay is permitted

```python
from switches import single, xy
from variation import correct

def inspect_window(u, b, variation, m=32):
    X, y = xy(u, b, m)
    alarm_if_at_most_one_jump = float(single(u, b, m).min())
    fit = correct(X, y, variation, iterations=64, tolerance=0.00005)
    return alarm_if_at_most_one_jump, fit.step, fit.upper
```

The first number has the stated guarantee only when there is at most one switch. `step.output` corresponds only to `b[m-1:]`; for the complete block, it guarantees a saving of at least `step.gain_lower` and baseline RMS of at least `step.rms_lower`. `upper` bounds the **minimum distance to the model set**, not the unknown true error. Switch-count and variation assumptions cannot substitute for one another. See the [dynamic method](DYNAMIC.md) for integration details.

## Scalar units

- `variation` is the sum of Euclidean lengths of subsequent tap changes, including the change in the first sample after calibration. Without calibration, total variation within the block starts at the second row.
- `PrefixGuard.energy` bounds the L2 norm of additional clean-response defects. The `defect` of `Queries.rms`, `Queries.difference` and `correct` is instead a segment RMS defect budget, which must be converted using the square root of the row count. Measurement noise is distinct from clean-response defects.
- The optional variation of `IntGuard` uses integer units of the whitened norm; see the [sample-by-sample proof](THEORY.md) for conversion details. Once exact preloaded centers and widths are supplied, integer decisions do not require NumPy.
- In `Packet(m, variation, bits)`, `bits` denotes **additional fractional bits** beyond the original input/output counts. Each input returns a tuple of committed samples, possibly empty. Use `finish()` to release the remaining samples at the end. Check saturation separately for narrower output ranges; rounding individual outputs does not preserve the original guarantee.
