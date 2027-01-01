from probe import *
from switches import single
from frontier import *
from switch_dev import brute
def test():
    rng=np.random.default_rng(955);err=0
    for m in [1,2,5]:
        for j in range(7):
            u=rng.normal(size=18);y=rng.normal(size=18)
            if j==0:u[:]=2.
            X,z=xy(u,y,m)
            exact=np.array([brute(X,z,k) for k in range(4)])
            prev=None
            for a in levels(u,y,m,3,6,32):
                p=a.profile
                if prev:
                    assert (p.lower>=prev.lower-1.e-9).all() and (p.upper<=prev.upper+1.e-9).all()
                err=max(err,float(np.max(p.lower-exact)),float(np.max(exact-p.upper)))
                prev=p
            err=max(err,float(max(p.upper-p.lower)))
    assert err<1.e-8
    return err
def one(item):
    u,d,y,f,prior=item
    exact=single(u,y,m).min()
    stages=list(levels(u,y,m,8,128,7))
    out={'exact':exact}
    for j in [0,2,4,7]:
        a=stages[min(j,len(stages)-1)]
        p=a.profile
        assert p.lower[1]<=exact+1e-8 and p.upper[1]>=exact-1e-8
        out[f'count{j}']=a.fitted
        out[f'necessary{j}']=p.necessary(.05)
        for k in (1,2,3,4,6,8):
            out[f'bound{k}_{j}']=p.lower[k]
            out[f'gap{k}_{j}']=p.upper[k]-p.lower[k]
            out[f'hit{k}_{j}']=int(p.lower[k]>.05)
    return out
if __name__=='__main__':
    id=sys.argv[1];plan=read(D/(id+'.plan.json'));groups=plan['groups']
    err=test()
    rows=[one(r) for r in load(read(D/(id+'.seed.json'))['seed'],groups)]
    out={k:float(np.mean([r[k] for r in rows])) for k in rows[0]}
    out['small_error']=err
    output(id,{'metrics':out,'groups':groups},rows)
