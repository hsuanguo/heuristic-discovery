"""Readable definitions for the compressed artifacts. The deployed f uses FFT."""
import numpy as np


def explain(x, *, direct=False):
    """Return the decision and the five statistics. For a single nonzero complex IQ frame."""
    x = np.asarray(x, dtype=np.complex128)
    if (x.shape not in ((128,), (256,)) or not np.isfinite(x).all() or not x.any()):
        raise ValueError('Expected 128 or 256 finite IQ samples, nonzero frame')
    radius = np.abs(x)
    r = radius / np.sqrt(np.mean(radius**2))
    unit = np.divide(x, radius, where=radius>0, out=np.zeros_like(x))
    def peak(order):
        v = unit**order * r**2
        if direct:
            basis = np.exp((-2j*np.pi/512)*np.outer(np.arange(512),np.arange(len(v))))
            spectrum = basis@v
        else:
            spectrum = np.fft.fft(v, n=512)
        return np.max(np.abs(spectrum)) / np.sqrt(len(v))

    h2, h4 = peak(2), peak(4)
    spread = np.std(r**2)-2.7*np.std(r)
    def probe(k):
        t = np.pi*k*r
        return np.divide(np.sin(t),t,out=np.ones_like(t),where=t!=0).mean()
    c16, c64 = probe(3.7), probe(7)
    if h2 > 6:
        index = 0
    elif spread > -.256:
        index = 2 if h4 < 3.5 else 1
    elif c16 < -.01:
        index = 3
    else:
        index = 4 if c64 < -.0035 else 5
    return index, dict(h2=float(h2), h4=float(h4), spread=float(spread),
                       c16=float(c16), c64=float(c64))


def tiny_reference(x):
    r = np.abs(x)
    r = r/np.mean(r)
    angle = np.diff(np.angle(x))
    scores = [abs(np.mean(np.exp(1j*k*angle))) for k in (2,4)]
    scores.extend(-np.mean(np.cos(k*r)) for k in (4.2,8.3,18))
    scores.append(.16)
    return int(np.argmax(scores))
