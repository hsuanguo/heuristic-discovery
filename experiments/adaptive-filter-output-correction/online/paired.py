from study import *
import math
import numpy as np
from concurrent.futures import ProcessPoolExecutor
def wilson(a):
    x=np.array(a,float);n=len(x);z=1.959963984540054;p=x.mean()
    assert np.all((x==0)|(x==1))
    center=p+z*z/(2*n)
    span=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return dict(mean=p,low=max(0.,(center-span)/(1+z*z/n)),high=min(1.,(center+span)/(1+z*z/n)),n=n,count=int(x.sum()))
def cases(samples,seed=411768):
    keys=list(samples)
    V=np.column_stack([samples[k] for k in keys]).astype(float)
    assert np.all(np.isfinite(V))
    g=len(V)
    rng=np.random.default_rng(seed)
    a=rng.integers(0,g,(10000,g),dtype=np.int32)
    weights=np.array([np.bincount(r,minlength=g) for r in a],float)
    ranks=weights@V/g
    return {key:dict(mean=float(V[:,i].mean()),low=float(np.quantile(ranks[:,i],.025)),high=float(np.quantile(ranks[:,i],.975)),n=g) for i,key in enumerate(keys)}
def batches(id,worker):
    plan=read(D/(id+'.plan.json'));g=plan['groups'];seed=read(D/(id+'.seed.json'))['seed']
    chunks=[(seed,i,min(i+4,g)) for i in range(0,g,4)]
    jobs=int(os.environ.get('CERT_WORKERS','6'))
    rows=[]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for i,records in enumerate(pool.map(worker,chunks)):
            rows.extend(records)
            if i%16==15:print('Completed',len(rows),'of',g,flush=True)
    assert len(rows)==g
    return rows
