"""Regression tests for the optional, unscored prediction interface."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np
from predict import frame, MODELS, MIN_COMPONENT_PEAK, MAX_COMPONENT_PEAK


class PredictionInterface(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(7)
        phase = rng.integers(0, 4, 256)*np.pi/2
        self.x = np.exp(1j*(phase + .74 + .09*np.arange(256)))

    def test_normal_and_boundaries(self):
        for n in (128, 256):
            x = self.x[:n]
            peak = max(np.max(np.abs(x.real)), np.max(np.abs(x.imag)))
            for amplitude in (MIN_COMPONENT_PEAK, 1.0, MAX_COMPONENT_PEAK):
                with self.subTest(n=n, amplitude=amplitude):
                    # Binary power-of-two scales, exact endpoints on a real component.
                    y = (x / peak)*amplitude
                    accepted = frame(y)
                    np.testing.assert_array_equal(accepted, y)
                    self.assertEqual(accepted.dtype, np.complex128)
                    for name, model in MODELS.items():
                        with np.errstate(over='raise', invalid='raise', divide='raise'):
                            self.assertEqual(int(model(accepted)), int(model(x)), name)

    def test_invalid_frames(self):
        for y in (
            self.x*1e-170, self.x*1e170,
            np.full(128, np.nextafter(MIN_COMPONENT_PEAK, 0), complex),
            np.full(128, np.nextafter(MAX_COMPONENT_PEAK, np.inf), complex),
            np.zeros(128, complex), np.full(256, complex(np.inf, 0)),
            np.full(256, complex(0, np.nan)), np.ones(128), self.x[:127],
            self.x.reshape(16, 16),
        ):
            with self.subTest(shape=y.shape, dtype=y.dtype):
                with self.assertRaises(ValueError):
                    frame(y)

    def test_complex64_conversion(self):
        x = self.x.astype(np.complex64)
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            y = frame(x)
        self.assertEqual(y.dtype, np.complex128)
        np.testing.assert_array_equal(y, x)

    def test_extended_precision_does_not_overflow_conversion(self):
        if np.finfo(np.longdouble).max <= np.finfo(np.float64).max:
            self.skipTest('longdouble has no wider exponent range on this platform')
        x = np.ones(128, dtype=np.clongdouble)
        for scale in (np.longdouble('1e400'), np.longdouble('1e-400')):
            with np.errstate(over='raise', invalid='raise', divide='raise'):
                with self.assertRaises(ValueError):
                    frame(x*scale)

    def test_cli_rejects_extremes_without_prediction(self):
        script = Path(__file__).with_name('predict.py')
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)/'frame.npy'
            for scale in (1e-170, 1e170, 1.0):
                np.save(p, self.x*scale)
                for name in MODELS:
                    with self.subTest(scale=scale, name=name):
                        result = subprocess.run(
                            [sys.executable, str(script), str(p), '--model', name],
                            capture_output=True, text=True,
                        )
                        if scale == 1.0:
                            self.assertEqual(result.returncode, 0, result.stderr)
                            self.assertEqual(result.stdout.split()[0], name)
                        else:
                            self.assertNotEqual(result.returncode, 0)
                            self.assertEqual(result.stdout, '')
                            self.assertIn('outside safe numerical range', result.stderr)
                            self.assertNotIn('RuntimeWarning', result.stderr)


if __name__ == '__main__':
    unittest.main()
