"""Flat-channel diagnostic only. The oracle is given exact SNR, gain, CFO and phase."""
import numpy as np
from channel import constellation, cells, simulate, SPLITS
from evaluate import estimate, dump
from common import finish


def undo(seed, count, n, snr, label):
    x = simulate(seed,count,n,'flat',snr,label)
    g = np.random.default_rng([seed,n,0,int(snr),label])
    s = g.choice(constellation(label),(count,n+16))[:,8:n+8]
    f = g.uniform(-.08,.08,(count,1))
    a = np.exp(2j*np.pi*g.uniform(0,1,(count,1)))
    w = g.standard_normal(x.shape)+1j*g.standard_normal(x.shape)
    gain = 10.**g.uniform(-.6,.6,(count,1))
    phase = a*np.exp(2j*np.pi*f*np.arange(n))
    assert np.allclose(x/gain, s*phase+(10.**(-snr/20)/np.sqrt(2))*w,rtol=1e-12,atol=1e-12)
    return x/gain/phase


def score(x, points, inv):
    d = abs(x[...,None]-points)**2 * (-inv)
    top = d.max(-1)
    return (top+np.log(np.exp(d-top[...,None]).mean(-1))).sum(1)


def classify(x, snr):
    inv = 10.**(snr/10)
    likelihood = []
    for j in range(6):
        c = constellation(j)
        if j<3:
            likelihood.append(score(x,c,inv))
        else:
            u = np.unique(c.real)
            likelihood.append(score(x.real,u,inv)+score(x.imag,u,inv))
    return np.array(likelihood).argmax(0)


def oracle(seed,count):
    rows, levels, matrix = [],[],np.zeros((6,6),int)
    for n,mode,snr,label in cells():
        if mode!='flat':
            continue
        x = undo(seed,count,n,snr,label)
        pred = classify(x,snr)
        np.add.at(matrix[label],pred,1)
        rows.append(pred==label)
        levels.append(snr)
    z,db = np.array(rows),np.array(levels)
    return dict(overall=estimate(z), by_db={str(k):estimate(z[db==k]) for k in np.unique(db)},
                matrix=matrix.tolist(), count=z.size)


if __name__=='__main__':
    info = oracle(*SPLITS['dev'])
    print(info)
    finish('ideal_dev.json',info)
