"""Post-hoc, fixed last-stage separability. Never tune the threshold on these data."""
import json
import numpy as np
from channel import cells, simulate, SNRS
from evaluate import dump, OUT
from final import CHOSEN, verify


def main():
    verify()
    lock = json.loads((OUT/'seed.json').read_text())
    data = np.load(OUT/'main.npz',allow_pickle=False)
    pred = data['pred'][data['names'].tolist().index(CHOSEN)]
    groups = {(d,j):[] for d in SNRS for j in (4,5)}
    for i,key in enumerate(cells()):
        length,mode,db,label = key
        if label not in (4,5):
            continue
        # All and only these outputs go through C(7). Verify the recorded decision.
        passed = pred[i]>=4
        x = simulate(lock['seed'],pred.shape[1],*key)[passed]
        r = abs(x)
        r /= np.sqrt((r*r).mean(axis=1,keepdims=True))
        z = np.sinc(7*r).mean(1)
        assert np.array_equal(5-(z<-.0035),pred[i,passed])
        groups[db,label].append(z)
    out = {}
    for db in SNRS:
        a,b = [np.sort(np.concatenate(groups[db,j])) for j in (4,5)]
        # Fraction of 64QAM/256QAM pairs in the right order, ties split evenly.
        below = np.searchsorted(a,b,'left')
        at = np.searchsorted(a,b,'right')
        auc = (below+at).mean()/(2*len(a))
        print(db, len(a),len(b),auc)
        out[db] = dict(auc=float(auc))
        for k,v in [('64QAM',a),('256QAM',b)]:
            out[db][k] = dict(n=v.size,predict64=int((v<-.0035).sum()),
                              quantiles=np.quantile(v,[.10,.25,.50,.75,.90]).tolist())
    mask = data['keys'][:,2]=='5'
    labels = data['keys'][mask,3,None].astype(int)
    ref = data['pred'][data['names'].tolist().index('radial')]
    changes = (pred[mask]==labels).astype(int)-(ref[mask]==labels)
    out['net_at_5'] = changes.sum(1).reshape(-1,6).sum(0).tolist()
    dump('last_stage.json',out)


if __name__=='__main__':
    main()
