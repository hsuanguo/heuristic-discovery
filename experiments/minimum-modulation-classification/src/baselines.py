"""Build all prespecified compact comparators from fit. No dev tuning."""
import numpy as np
from common import (export, table, source, literal as l, peak, best_cut, validate, finish)


def feats(x, y):
    x = x / np.sqrt(np.mean(abs(x)**2, axis=1, keepdims=True))
    r = abs(x)
    return (y, r.std(1), peak(x, 2), peak(x, 4), np.mean(r**4, 1),
            -np.mean(abs(r-.45)<.09, 1), -np.mean(abs(r-.22)<.07, 1),
            np.cos(10*r-.8).mean(1), np.cos(20*r-.65).mean(1))


def main():
    y, s, p, q, moment, a, b, c, d = table('fit', feats)
    pre = y < 3
    t, _ = best_cut(s, pre, np.arange(200, 351, 2)/1000)
    u, _ = best_cut(-p[pre], y[pre] == 0, -np.arange(26, 76)/100)
    sel = pre & (p <= -u)
    v, _ = best_cut(-q[sel], y[sel] == 1, -np.arange(20, 85)/100)
    prefix = ('x=x/sqrt(mean(abs(x)**2));r=abs(x)\n'
              'h=lambda k:abs(fft.fft(x**k,512)).max()/len(x)\n'
              f'if std(r)<{l(t)}:return 0 if h(2)>{l(-u)} else 1+(h(4)<={l(-v)})\n')
    print(prefix)
    designs = {
        'moment': (moment, moment, 'm=mean(r**4)\n', 'm','m', np.arange(125, 165)/100),
        'rings': (a, b, '', '-mean(abs(r-.45)<.09)', '-mean(abs(r-.22)<.07)', np.arange(-60, 1)/200),
        'radial': (c, d, '', 'mean(cos(10*r-.8))', 'mean(cos(20*r-.65))', np.arange(-30, 1)/100),
    }
    results = {}
    for name, (first, second, temp, expr1, expr2, cuts) in designs.items():
        mask = (s >= t) & ~pre
        # Count two-threshold QAM trees exactly via matrix multiplication.
        low = (first[mask,None] < cuts).astype(float)
        mid = (second[mask,None] < cuts).astype(float)
        hits = (low.T @ (y[mask] == 3))[:,None] + (1-low).T @ (
            mid * (y[mask,None]==4) + (1-mid) * (y[mask,None]==5))
        if name == 'moment':
            hits[cuts[:,None]>=cuts] = -1
        i, j = np.unravel_index(hits.argmax(), hits.shape)
        body = f'return 3 if {expr1}<{l(cuts[i])} else 4 if {expr2}<{l(cuts[j])} else 5'
        code = source(prefix+temp+body)
        results[name] = dict(fit_qam_hits=int(hits[i,j]), size=export(name, code),
                             trees=int(np.sum(hits>=0)), code=code)
        print(results[name])
    info = validate('base_dev', list(designs), 'moment')
    results['primary'] = min(designs, key=lambda k: (-info[k]['all']['hits'], info[k]['size']))
    print('primary', results['primary'])
    finish('base_fit.json', results)


if __name__ == '__main__':
    main()
