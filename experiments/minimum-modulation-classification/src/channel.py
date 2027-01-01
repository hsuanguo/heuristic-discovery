"""Synthetic single-carrier baseband. Never normalize a measured frame by its label."""
from itertools import product
import numpy as np

NAMES = ('BPSK', 'QPSK', '8PSK', '16QAM', '64QAM', '256QAM')
LENGTHS = (128, 256)
SNRS = (5, 10, 15, 20, 25, 30)
MAIN = ('flat', 'mix')
EXTRA = {'floor': (0,), 'aligned': (np.inf,), 'severe': (15, 25),
         'twice': (15, 25), 'phase': (15, 25), 'shift': (8, 13, 18, 23, 28)}
SPLITS = {'fit': (10703, 96), 'dev': (21811, 128), 'check': (35933, 192)}


def constellation(label):
    m = 2 ** (label + 1) if label < 3 else 4 ** (label - 1)
    if label < 3:
        return np.exp(2j * np.pi * np.arange(m) / m)
    k = int(np.sqrt(m))
    u = np.arange(1 - k, k, 2)
    return (u + 1j * u[:, None]).ravel() / np.sqrt(2 * (m - 1) / 3)


def pulse(t, beta=.35):
    # Raised cosine, including the removable singularity.
    z = 2 * beta * t
    return np.sinc(t) * np.divide(np.cos(np.pi * beta * t), 1 - z*z,
                                  out=np.full_like(t, np.pi/4), where=abs(abs(z)-1) > 1e-8)


def simulate(seed, count, n, mode, snr, label):
    mode_id = (*MAIN, *EXTRA).index(mode)
    g = np.random.default_rng([seed, n, mode_id, 999 if np.isinf(snr) else int(snr), label])
    t = np.arange(n, dtype=float)[None, :]
    if mode == 'twice':
        t *= .5
    shape = count, 1
    def draw(low, high):
        return g.uniform(low, high, shape)

    def phasor():
        return np.exp(2j * np.pi * draw(0, 1))

    s = g.choice(constellation(label), (count, n+16))
    f = draw(-.08, .08)
    if mode == 'aligned':
        f *= 0
    if mode in ('flat', 'aligned'):
        y = s[:, 8:n+8]
    else:
        if mode == 'severe':
            comp, echo, tau, ppm, image = .2, .38, .28, 500, .14
        elif mode == 'shift':
            comp, echo, tau, ppm, image = .10, .16, .08, 130, .05
            f = draw(-.18, .18)
        else:
            comp, echo, tau, ppm, image = .08, .12, .06, 100, .04
        s /= np.sqrt(1 + draw(0, comp)*abs(s)**2)
        h = draw(0, echo) * phasor()
        s[:, 1:] += h*s[:, :-1]
        off = .5 if mode == 'twice' else tau
        sample = t * (1 + 1e-6*draw(-ppm, ppm)) + draw(-off, off)
        nearest = np.rint(sample).astype(int)
        d = sample - nearest
        y = np.zeros_like(d, dtype=complex)
        rows = np.arange(count)[:, None]
        for k in range(-5, 6):
            y += s[rows, nearest + 8 + k] * pulse(d-k, .22 if mode == 'shift' else .35)
    y = y * phasor() * np.exp(2j*np.pi*f*t)
    if mode == 'phase':
        y *= np.exp(1j*np.cumsum(g.normal(0, .09, y.shape), axis=1))
    noise = g.standard_normal(y.shape) + 1j*g.standard_normal(y.shape)
    y += (10.**(-snr/20) / np.sqrt(2)) * noise
    if mode not in ('flat', 'aligned'):
        y += draw(0, image) * phasor() * y.conj()
    return np.ascontiguousarray(y * 10.**draw(-.6, .6))


def cells(extra=False):
    modes = EXTRA if extra else dict.fromkeys(MAIN, SNRS)
    for n, mode in product(LENGTHS, modes):
        for db, label in product(modes[mode], range(6)):
            yield n, mode, db, label


def panel(seed, count, extra=False):
    for key in cells(extra):
        yield key, simulate(seed, count, *key)


def development(split):
    """Group equal lengths for faster development. Keep labels outside the classifier."""
    seed, reps = SPLITS[split]
    for length in LENGTHS:
        keys = [key for key in cells() if key[0] == length]
        yield np.vstack([simulate(seed, reps, *k) for k in keys]), np.repeat(keys, reps, axis=0)
