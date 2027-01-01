"""Descriptive sensitivity checks on locked predictions. No model selection."""
import numpy as np
from evaluate import OUT, estimate, dump
from channel import NAMES, SNRS


def main():
    z = np.load(OUT/'main.npz', allow_pickle=False)
    db = z['keys'][:,2].astype(int)
    label = z['keys'][:,3].astype(int)
    data = {str(k):(p==label[:,None]).astype(np.int8) for k,p in zip(z['names'],z['pred'])}
    change = data['rmsn']-data['radial']
    out = {'snr_minimum':{},'recall':{},'net_by_db':{}}
    for d in SNRS:
        mask = db>=d
        out['snr_minimum'][d] = dict(n=change[mask].size,delta=estimate(change[mask]),
                                     accuracy=estimate(data['rmsn'][mask]))
        out['net_by_db'][d] = int(change[db==d].sum())
    for name,v in data.items():
        out['recall'][name] = [[estimate(v[(db==d)&(label==j)]) for d in SNRS] for j in range(6)]
    out['sinc_vs_sine'] = estimate(data['sinc']-data['sine'])
    out['balance_vs_sinc'] = estimate(data['balanced']-data['sinc'])
    out['balance_vs_primary_64'] = estimate((data['balanced']-data['rmsn'])[label==4])
    dump('breakdown.json',out)
    print(out['net_by_db'],out['sinc_vs_sine'],out['balance_vs_sinc'],out['balance_vs_primary_64'])


if __name__=='__main__':
    main()
