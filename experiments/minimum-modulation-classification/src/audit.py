"""Recompute all reported table cells from paired predictions and integer counts."""
import argparse
import json
from pathlib import Path
import numpy as np
from channel import cells,NAMES
from final import METHODS, CHOSEN, BASE, MAIN_REPS, EXTRA_REPS, verify
from evaluate import digest


def ci(total, squares, n):
    # Sufficient statistics for each stratum instead of expanding centered vectors.
    k = len(total)
    avg = total.sum()*100/(k*n)
    variance = np.sum(n*squares-total**2)/(n*n*(n-1)*k*k)
    half = 196*np.sqrt(variance)
    return np.array([avg,avg-half,avg+half])


def audit(directory,extra):
    filename = 'stress' if extra else 'main'
    n = EXTRA_REPS if extra else MAIN_REPS
    data = np.load(directory/(filename+'.npz'),allow_pickle=False)
    keys = list(cells(extra))
    assert np.array_equal(data['keys'],np.array(keys))
    assert tuple(data['names'])==METHODS
    p = data['pred']
    assert p.dtype==np.uint8 and p.shape==(len(METHODS),len(keys),n) and p.max()<6
    results = json.loads((directory/(filename+'.json')).read_text())
    assert tuple(results)==METHODS
    groups = {}
    for i,(length,mode,level,j) in enumerate(keys):
        db = str(float(level)) if extra else str(level)
        for name in ('all',str(length),mode,db,f'{length}/{db}',f'{mode}/{db}',NAMES[j]):
            groups.setdefault(name,[]).append(i)
    labels = np.array([k[-1] for k in keys])
    correct = (p==labels[None,:,None]).astype(np.int64)
    checks = 0
    for m,model in enumerate(METHODS):
        row = results[model]
        assert set(row)==set(groups)|{'confusion'}
        confusion = np.vstack([np.bincount(p[m,labels==j].ravel(),minlength=6) for j in range(6)])
        assert np.array_equal(confusion,row['confusion'])
        for key,idx in groups.items():
            s = row[key]
            x = correct[m,idx]
            hit = x.sum(1)
            assert s['hits']==hit.sum() and s['n']==x.size
            def match(k,v):
                assert np.allclose(s[k],v,rtol=0,atol=.00000051),(model,key,k,s[k],v)
            match('accuracy',ci(hit,hit,n))
            for field,base in [('delta',BASE),('vs_chosen',CHOSEN)]:
                d = x-correct[METHODS.index(base),idx]
                match(field,ci(d.sum(1),(d*d).sum(1),n))
                if base==BASE:
                    assert s['wins']==(d==1).sum() and s['losses']==(d==-1).sum()
            checks += 1
    print(filename,'frames',len(keys)*n,'groups checked',checks,'methods',len(METHODS))
    if not extra:
        primary = results[CHOSEN]['all']
        print('beats preselected baseline:',primary['delta'][1]>0)
        print('correct',primary['hits'],'recovered',primary['wins'],'lost',primary['losses'])
        # By-design balanced classes. A constant decision must hit exactly one sixth.
        assert (labels==0).sum()*6==len(keys)
        print('negative control: constant label 0 hits',int((labels==0).sum()*n))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory',type=Path,nargs='?',default=Path('results'))
    path = parser.parse_args().directory
    verify()
    assert json.loads(Path('results/seed.json').read_text())['manifest']==digest('results/manifest.json')
    for extra in (False,True):
        audit(path,extra)
