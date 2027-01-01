from probe import *
from switches import *
from itertools import combinations
def brute(X,z,k):
    l=len(z)
    def check(x):
        b=[0,*x,l]
        return sum(cost(X[i:j],z[i:j]) for i,j in zip(b,b[1:]))
    return math.sqrt(min(check(c) for c in combinations(range(1,l),k))/l)
def test():
    rng=np.random.default_rng(993)
    err=0.
    for m in (1,2,4):
        for i in range(10):
            u=rng.normal(size=17);y=rng.normal(size=17)
            if i==0:u[:]=1
            X,z=xy(u,y,m)
            for k in range(4):
                exact=brute(X,z,k)
                fine=profile(u,y,m,k,cell=1)
                coarse=profile(u,y,m,k,cell=5,offsets=(0,2))
                assert coarse.lower[k]<=exact+1.e-8 and coarse.upper[k]>=exact-1.e-8
                # At one-row cells the grid *upper* is exact. Relaxed cuts may still drop one row.
                err=max(err,abs(exact-fine.upper[k]))
                if k<=1:err=max(err,abs(exact-fine.lower[k]))
    assert err<1.e-8
    return err
def one(item):
    u,d,y,f,prior=item
    g=(f-y)[m-1:]
    r={'real':np.linalg.norm(g)/np.sqrt(L)}
    p=profile(u,y,m,8,128,(0,64))
    assert np.all(p.lower<=p.upper+1.e-8)
    assert p.lower[1]<=r['real']+1.e-8
    for k in (1,2,3,4,6,8):
        r[f'lower{k}']=p.lower[k];r[f'upper{k}']=p.upper[k]
        r[f'trim{k}']=trim(u,y,m,k,128)
        r[f'pass{k}']=int(p.lower[k]>.05)
    r['necessary']=p.necessary(.05)
    return r
if __name__=='__main__':
    id=sys.argv[1];plan=read(D/(id+'.plan.json'));groups=plan['groups']
    err=test()
    rows=[one(r) for r in load(read(D/(id+'.seed.json'))['seed'],groups)]
    out={k:float(np.mean([r[k] for r in rows])) for k in rows[0]}
    out['small_error']=err
    output(id,{'metrics':out,'groups':groups},rows)
