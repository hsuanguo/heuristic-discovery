"""Fit early PSK decisions using weighted fourth-order coherence and envelope statistics."""
from common import np, source, literal as L, table, export, finish, validate, best_cut

GAMMA = (0, 1, 2, 3, 4)
POWERS = (.1, .25, .4, .5, .6, .75, 1., 1.5, 2, 3)
QAM = 'return 3 if mean(cos(10*r-.8))<-.13 else 5-(mean(cos(20*r-.65))<-.07)'


def gates(r):
    stats = {}
    std = r.std(1)
    mean = r.mean(1)
    stats['std(log(r+1e-9))'] = np.log(r+1e-9).std(1)
    for a in POWERS:
        ra = r**a
        expr = 'r' if a==1 else 'r**'+L(a)
        stats['std('+expr+')'] = ra.std(1)
        if a not in (1, 2):
            stats['-mean('+expr+')' if a<2 else 'mean('+expr+')'] = ra.mean(1)*(-1 if a<2 else 1)
    for c in np.arange(1.5, 5.01, .25):
        stats[f'{L(c)}*std(r)-mean(r**4)'] = c*std-(r**4).mean(1)
    for c in np.arange(.05,.91,.05):
        stats[f'mean(r<{L(c)})'] = (r<c).mean(1)
    return stats


def feats(x, y):
    r = abs(x)
    r /= np.sqrt((r*r).mean(1, keepdims=True))
    u = np.exp(2j*np.angle(x))
    def peak(k, power):
        z = u**(k//2) * r**power
        return abs(np.fft.fft(z,512)).max(1)/x.shape[1]
    second = peak(2,1)
    q = np.array([peak(4,g) for g in GAMMA]).T
    a, b = (np.cos(10*r-.8).mean(1)<-.13), (np.cos(20*r-.65).mean(1)<-.07)
    qam = np.where(a, 3, 5-b)
    return y, second, q, np.array(list(gates(r).values())).T, qam


def search():
    y, second, qs, tests, qam = table('fit', feats)
    bpsk = second>.46
    sel = ~bpsk
    keep = (qam==y) & sel
    hits0 = int((bpsk & (y==0)).sum() + keep.sum())
    records = []
    for idx, gate in enumerate(gates(np.ones((2,3)))):
        s = tests[:,idx]
        low, high = np.quantile(s, [.3, .8])
        cuts = np.unique(np.round(np.linspace(low, high, 100), 3))
        truth = (s[:,None]<cuts).astype(float)
        for j,g in enumerate(GAMMA):
            thresholds = np.arange(16,73)/100
            votes = qs[:,j,None]<thresholds
            z = (np.where(votes, 2, 1)==y[:,None]) & sel[:,None]
            gains = truth.T @ (z.astype(float)-keep[:,None])
            a,b = np.unravel_index(gains.argmax(),gains.shape)
            weight = ('*r**'+str(g)) if g>1 else ('*r' if g else '')
            body = ('r=abs(x);r=r/sqrt(mean(r*r))\n'
                    f'h=lambda k:abs(fft.fft(exp(1j*k*angle(x)){weight},512)).max()/len(x)\n'
                    'if h(2)>.46:return 0\n'
                    f'if {gate}<{L(cuts[a])}:return 1+(h(4)<{L(thresholds[b])})\n'+QAM)
            # For g != 1 account for the second-order test actually emitted.
            code = source(body)
            records.append(dict(gate=gate, power=g, cutoff=cuts[a], threshold=thresholds[b],
                                proxy_hits=hits0+int(gains[a,b]), size=len(code),
                                code=code, trees=gains.size))
    return records


def main():
    records = search()
    # The main deployable branch uses the same radial weight in both peaks.
    ordered = sorted(records, key=lambda v:(-v['proxy_hits'],v['size']))
    for g in GAMMA:
        print('proxy', next(v for v in ordered if v['power']==g))
    chosen = {}
    for name, match in [('early', lambda v: v['gate']=='std(r)'),
                        ('gate', lambda v: True)]:
        best = next(v for v in ordered if v['power']==1 and v['size']<=256 and match(v))
        chosen[name] = best
        print(name, best)
        export(name,best['code'])
    validate('gates_dev', ['radial', *chosen], 'radial')
    finish('gates_fit.json', dict(chosen=chosen, trees=sum(v['trees'] for v in records),
           leaders=[{k:v for k,v in rec.items() if k!='code'} for rec in ordered]))


if __name__ == '__main__':
    main()
