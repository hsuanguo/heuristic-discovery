"""Statistical reference. No class, SNR or mode is passed to the predictor."""
import numpy as np
from channel import development, SPLITS, cells
from common import labels, peak, finish
from evaluate import summarize


def features(x):
    x = x/np.sqrt((abs(x)**2).mean(1, keepdims=True))
    r = abs(x)
    unit = x/r
    powers = [peak(x,2), peak(x,4), peak(unit,4), peak(x/np.sqrt(r),4),
              peak(x/r**.75,4), peak(unit,8)]
    cols = [r.std(1), (r**4).mean(1), r.max(1), (r < .3).mean(1),
            (r > 1.65).mean(1), *powers]
    for k in (6, 10, 14, 17, 20, 23, 28, 32, 41):
        z = np.exp(1j*k*r).mean(1)
        cols += [z.real, z.imag, abs(z)]
    return np.column_stack(cols)


def fit():
    # One regularized Gaussian per class and training SNR. Integrate out SNR at test time.
    rows = [(features(x), labels(meta), meta[:,2].astype(int)) for x,meta in development('fit')]
    X, y, db = [np.concatenate(v) for v in zip(*rows)]
    means, invs, offsets = [], [], []
    for j in range(6):
        for d in np.unique(db):
            z = X[(y==j)&(db==d)]
            cov = np.cov(z.T)
            cov += np.diag(.10*cov.diagonal() + 1e-6)
            means.append(z.mean(0))
            invs.append(np.linalg.inv(cov))
            offsets.append(np.linalg.slogdet(cov)[1])
    return np.array(means), np.array(invs), np.array(offsets)


def predict(X, model):
    scores = []
    for mean, inv, offset in zip(*model):
        z = X-mean
        scores.append(-.5*((z @ inv*z).sum(1) + offset))
    return np.logaddexp.reduce(np.array(scores).reshape(6,-1,len(X)), axis=1).argmax(0)


def main():
    model = fit()
    p, dist = [], {}
    keys = list(cells())
    for x, meta in development('dev'):
        X = features(x)
        p.append(predict(X, model))
        for j in range(6):
            for d in (5,10,15,25):
                sel = (labels(meta)==j) & (meta[:,2].astype(int)==d)
                z = X[sel, :11]
                dist[f'{x.shape[1]}/{j}/{d}'] = np.round(np.quantile(z, [.1,.5,.9], axis=0),4).tolist()
    pred = np.concatenate(p).reshape(1,len(keys),-1)
    assert pred.shape[-1] == SPLITS['dev'][1]
    info = summarize(pred, ['qda'], 'qda')['qda']
    print('QDA', info['all'], info['confusion'])
    for j in range(6):
        for d in (5,10,15,25):
            print(j,d,*dist[f'128/{j}/{d}'][1])
    finish('reference.json', dict(dev=info, quantiles=dist, coefficients=sum(t.size for t in model)))


if __name__ == '__main__':
    main()
