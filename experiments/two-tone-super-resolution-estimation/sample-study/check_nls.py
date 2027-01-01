"""Independent residual checks on the first batch of each noise law."""
import csv
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from nls import estimate, batches


def residual(p, x):
    # Explicit complex exponentials and an SVD least-squares amplitude solve.
    t = (np.arange(len(x)) - (len(x)-1)/2)/len(x)
    f = p[0] + np.array([-1,1])*np.sqrt(p[1])
    A = np.exp(2j*np.pi*t[:,None]*f)
    r = x - A@np.linalg.lstsq(A, x, rcond=None)[0]
    return np.r_[r.real,r.imag]


def params(f,n):
    return np.array([f.mean()*n, (np.diff(f)[0]*n/2)**2])


def check(y):
    starts, out = estimate(y)
    rss_err, worse, improvement = [], [], []
    for j, x in enumerate(y):
        p = params(out[j,:2],len(x))
        p[1] = max(p[1],1e-8)
        reference = residual(p,x)
        rss = reference @ reference
        rss_err.append(abs(rss-out[j,2]))
        base = residual(params(starts[j],len(x)),x)
        worse.append(rss-base@base)
        if j < 128:
            fit = least_squares(residual, p, args=(x,), bounds=([-np.inf,1e-8],np.inf),
                                ftol=1e-11, gtol=1e-11, xtol=1e-11)
            improvement.append((rss-2*fit.cost)/rss)
    assert max(rss_err) < 1e-8
    assert max(worse) < 1e-8
    assert max(improvement) < 1e-6
    print(len(y), 'max RSS discrepancy', max(rss_err), 'max RSS increase vs FB-ESPRIT', max(worse),
          'max relative RSS reduction after SciPy polish', max(improvement))


def paired():
    with Path(__file__).with_name('nls_counts.csv').open() as f:
        rows = list(csv.DictReader(f))
    with Path(__file__).with_name('noise_counts.csv').open() as f:
        old = list(csv.DictReader(f))
    assert len(rows) == len(old) == 20
    for r, archived in zip(rows, old):
        assert all(r[k] == archived[k] for k in r.keys() & archived.keys())
        for tol in ('100','20'):
            assert (int(r['q_win'+tol])-int(r['q_loss'+tol])
                    == int(r['diskq'+tol])-int(r['nls'+tol]))
    for noise in ('disk','gaussian'):
        def total(key):
            return sum(int(r[key]) for r in rows if r['noise'] == noise)
        n = total('trials')
        assert n == 50000 and total('invalid') == total('iteration_cap') == 0
        for tol in ('100','20'):
            w, l = total('q_win'+tol), total('q_loss'+tol)
            d = (w-l)/n
            margin = 1.96*np.sqrt(((w+l)/n-d*d)/(n-1))
            print(noise, tol, total('nls'+tol), w, l,
                  f'{100*d:+.3f} [{100*(d-margin):.3f}, {100*(d+margin):.3f}] pp')


if __name__ == '__main__':
    paired()
    for y in next(batches(0))[:2]:
        check(y)
