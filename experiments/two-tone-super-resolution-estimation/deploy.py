"""Unscored, range-checked entry points for the frozen two-tone estimators.

The CLI selects the relevant archive automatically. For Python calls, put
either src/est (Primary) or sample-study (the other methods) on PYTHONPATH.
Run the two archives in separate processes: both provide a module named adaptive.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np


# Guard each waveform before narrowing or taking a norm. At these endpoints
# the largest squared component is normal and its sum fits even for INT_MAX
# complex samples. Raw calibrated fits also use an 18th-power residual.
MIN_COMPONENT_PEAK = 2.0**-450
MAX_COMPONENT_PEAK = 2.0**450
METHODS = ("primary", "coverage", "diskq", "calibrated", "adaptive")


def _matrix(x, method):
    if not isinstance(x, np.ndarray) or x.dtype.kind != "c":
        raise ValueError("Expected a complex NumPy array")
    if method == "primary" and x.shape == (10,):
        x = x[None, :]
    if x.ndim != 2 or not x.shape[0] or max(x.shape) > np.iinfo(np.intc).max:
        raise ValueError("Expected a nonempty matrix of complex IQ records")
    if method == "primary" and x.shape[1] != 10:
        raise ValueError("Primary requires exactly ten samples")
    if method == "adaptive" and x.shape[1] != 64:
        raise ValueError("Adaptive replay requires exactly 64 samples")
    if x.shape[1] < 8:
        raise ValueError("Expected at least eight samples per record")
    return np.asarray(x)


def _checked(rows, calibrated=False, indices=None):
    if not np.isfinite(rows).all():
        raise ValueError("Every IQ sample must be finite")
    # Avoid abs(complex) and squares. Keep long double exponents until after
    # validation, including when the eventual complex128 cast would overflow.
    peaks = np.maximum(np.abs(rows.real).max(axis=1),
                       np.abs(rows.imag).max(axis=1)).astype(np.longdouble)
    low, high = MIN_COMPONENT_PEAK, MAX_COMPONENT_PEAK
    if calibrated:
        low, high = 2.0**-32, 2.0**32
    bad = (peaks < low) | (peaks > high)
    if bad.any():
        index = bad.argmax()
        if indices is not None:
            index = indices[index]
        raise ValueError(f"IQ record {index} outside safe numerical range: "
                         f"peak absolute I or Q component must be in [{low:g}, {high:g}]")
    return np.asarray(rows, dtype=np.complex128)


def _adaptive(rows):
    # Check only active prefixes. An unused suffix must not change a decision.
    pred = np.empty((len(rows), 2))
    lengths = np.zeros(len(rows), dtype=int)
    for n in range(24, 65, 8):
        active = np.flatnonzero(lengths == 0)
        if not active.size:
            break
        prefix = _checked(rows[active, :n], indices=active)
        from adaptive import step
        pair, stop = step(prefix)
        done = active[stop]
        pred[done] = pair[stop]
        lengths[done] = n
    return pred, lengths


def estimate(iq, method="primary"):
    """Return ordered frequencies, plus sample counts for adaptive replay.

    Primary uses paper coordinates. All other methods use cycles per sample.
    The calibrated method requires a known unit weak-tone magnitude.
    """
    if method not in METHODS:
        raise ValueError(f"Unknown estimator {method!r}")
    rows = _matrix(iq, method)
    if method == "adaptive":
        result = _adaptive(rows)
        pair = result[0]
    else:
        y = _checked(rows, calibrated=method == "calibrated")
        if method == "primary":
            from analytic import estimate as solve
        elif method == "coverage":
            from proposed import estimate as solve
        elif method == "diskq":
            from diskq import estimate as solve
        else:
            from calibrate import estimate as solve
        pair = solve(y)
        result = pair[0] if iq.ndim == 1 else pair
    if not np.isfinite(pair).all() or (pair[:, 0] > pair[:, 1]).any():
        raise ValueError("The estimator did not return finite ordered pairs")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=METHODS)
    parser.add_argument("file", type=Path, help="one complex NumPy .npy array")
    args = parser.parse_args()
    archive = "src/est" if args.method == "primary" else "sample-study"
    sys.path.insert(0, str(Path(__file__).resolve().parent / archive))
    try:
        answer = estimate(np.load(args.file, allow_pickle=False), args.method)
    except (ValueError, OSError, np.linalg.LinAlgError, FloatingPointError) as exc:
        parser.error(str(exc))
    if args.method == "adaptive":
        answer = {"frequencies": answer[0].tolist(), "lengths": answer[1].tolist()}
    else:
        answer = answer.tolist()
    print(json.dumps(answer, allow_nan=False))


if __name__ == "__main__":
    main()
