"""Optional integration tests. Build both sets of shared libraries first.

Run with python -m unittest -v test_deploy in the experiment directory.
Each CLI invocation imports the original solver in its own interpreter.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from deploy import estimate, MAX_COMPONENT_PEAK, MIN_COMPONENT_PEAK


ROOT = Path(__file__).resolve().parent
BLIND = ("primary", "coverage", "diskq")
ALL = (*BLIND, "calibrated", "adaptive")


def record(method):
    if method == "primary":
        t = np.linspace(-1., 1., 10)
        return np.exp(-.16j*t) + 3*np.exp(1j*(.24*t+.2))
    n = {"adaptive": 64, "calibrated": 48}.get(method, 55)
    t = np.arange(n)
    return (np.exp(2j*np.pi*.2*t) + 3*np.exp(2j*np.pi*.202*t))[None, :]


class Deployment(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "iq.npy"

    def run_cli(self, method, y, error=False):
        np.save(self.path, y)
        result = subprocess.run(
            [sys.executable, "-W", "error::RuntimeWarning", str(ROOT / "deploy.py"),
             method, str(self.path)], capture_output=True, text=True, cwd=self.path.parent,
            env={**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"})
        if error:
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(result.stdout, "")
            self.assertIn("outside safe numerical range", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_matches_frozen_solvers_on_paired_inputs(self):
        for method, module in zip(ALL, ("analytic", "proposed", "diskq", "calibrate", "adaptive")):
            with self.subTest(method=method):
                rng = np.random.default_rng(82)
                x = np.tile(record(method), (5, 1))
                x += .01*(rng.normal(size=x.shape) + 1j*rng.normal(size=x.shape))
                result = self.run_cli(method, x)
                folder = ROOT / ("src/est" if method == "primary" else "sample-study")
                # The reference bypasses deploy.py and invokes the frozen entry directly.
                code = ("import numpy as np, sys; from " + module + " import estimate; "
                        "out=estimate(np.load(sys.argv[1])); "
                        "np.savez(sys.argv[2], *(out if isinstance(out, tuple) else (out,)))")
                ref = self.path.with_suffix(".npz")
                subprocess.run([sys.executable, "-c", code, str(self.path), str(ref)],
                               cwd=folder, check=True)
                with np.load(ref) as expected:
                    if method == "adaptive":
                        np.testing.assert_array_equal(result["lengths"], expected["arr_1"])
                        result = result["frequencies"]
                    np.testing.assert_array_equal(result, expected["arr_0"])

    def test_inclusive_blind_boundaries_and_vector_shape(self):
        for method in BLIND:
            # I peaks exactly at one. Multiplication by i moves the peak to Q.
            t = np.arange(10 if method == "primary" else 55)
            a, b = (-.006, .008) if method == "primary" else (.200, .202)
            unit = .25*np.exp(2j*np.pi*a*t) + .75*np.exp(2j*np.pi*b*t)
            if method == "primary":
                self.assertEqual(np.shape(self.run_cli(method, unit)), (2,))
            for x in (unit, 1j*unit):
                with self.subTest(method=method, first=x[0]):
                    rows = np.stack([x*MIN_COMPONENT_PEAK, x, x*MAX_COMPONENT_PEAK])
                    y = np.array(self.run_cli(method, rows))
                    self.assertEqual(y.shape, (3, 2))
                    self.assertTrue(np.isfinite(y).all())
                    np.testing.assert_array_equal(y[0], y[1])
                    np.testing.assert_array_equal(y[1], y[2])

    def test_extreme_scales_rejected_by_cli(self):
        for method in ALL:
            for scale in (1e-170, 1e170):
                with self.subTest(method=method, scale=scale):
                    self.run_cli(method, record(method)*scale, error=True)

    def test_no_future_sample_check_after_stopping(self):
        t = np.arange(64)
        y = (np.exp(.20*2j*np.pi*t) + 3*np.exp(.202*2j*np.pi*t + .1j)
             + .001*np.exp(.44j*t))[None, :]
        ref = self.run_cli("adaptive", y)
        self.assertEqual(ref["lengths"], [24])
        y[:, 24:] = np.nan
        self.assertEqual(self.run_cli("adaptive", y), ref)
        # The first row has stopped. The second fails on the next prefix.
        batch = np.vstack((y, record("adaptive")))
        batch[1, 30] = 1e170
        self.assertIn("record 1 ", self.run_cli("adaptive", batch, error=True))

    def test_mixed_batches_and_just_outside_limits(self):
        for method in ALL:
            x = np.atleast_2d(record(method))
            low, high = ((2.**-32, 2.**32) if method == "calibrated"
                         else (MIN_COMPONENT_PEAK, MAX_COMPONENT_PEAK))
            for value in (0., np.nan, np.inf, -np.inf, np.nextafter(low, 0),
                          np.nextafter(high, np.inf), 1e170, 1e-170):
                for z in (complex(value, 0), complex(0, value)):
                    batch = np.vstack((x, np.full_like(x, z)))
                    with self.subTest(method=method, value=z), np.errstate(all="raise"):
                        with self.assertRaises(ValueError):
                            estimate(batch, method)

    def test_bad_type_and_shape(self):
        for method in ALL:
            cols = np.atleast_2d(record(method)).shape[1]
            for x in (True, np.zeros((0, cols), complex), np.ones((1, cols)),
                      np.ones((1, 1, cols), complex), np.ones((1, 7), complex),
                      np.ones((1, 0), complex), np.ones(cols + 1, complex)):
                with self.subTest(method=method, shape=np.shape(x)), self.assertRaises(ValueError):
                    estimate(x, method)
        for method, n in (("primary", 9), ("primary", 11), ("adaptive", 63), ("adaptive", 65)):
            with self.assertRaises(ValueError):
                estimate(np.ones((1, n), complex), method)

    def test_extended_precision_checked_before_narrowing(self):
        if np.finfo(np.longdouble).max <= np.finfo(float).max:
            self.skipTest("long double has no wider exponent range")
        for method in BLIND:
            x = record(method).astype(np.clongdouble)
            for factor in ("1e400", "1e-400"):
                with self.subTest(method=method, scale=factor), np.errstate(all="raise"):
                    with self.assertRaisesRegex(ValueError, "outside safe numerical range"):
                        estimate(x*np.longdouble(factor), method)

    def test_adaptive_prefix_guard(self):
        x = record("adaptive").copy()
        x[:, :24] *= 1e-170
        self.run_cli("adaptive", x, error=True)


if __name__ == "__main__":
    unittest.main()
