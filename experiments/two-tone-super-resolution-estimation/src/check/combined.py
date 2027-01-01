"""Recompute the nested-orbit correction and two limits, using only NumPy and the raw output."""
from summarize import *
def main():
    validate()
    for row in Path('fine/lock.sha256').read_text().splitlines():
        ref,name=row.split()
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==ref
    def get(file,base,sizes,n):
        z=np.load(file);a=z['jobs'];x=z['records']
        assert a.tolist()==[[k,base+(100000 if n==100 else 10000)*k+j,n,262144] for k,r in enumerate(sizes) for j in range(r)]
        assert np.isfinite(x).all() and x.shape==(sum(sizes),n,8)
        return [x[a[:,0]==i].reshape(-1,8) for i in range(3)]
    u=get('out/bound.npz',691200000,[273,81,46],100)
    v=get('fine/results.npz',739050000,[96,40,24],25)
    assert all((r[:,0]>=0).all() and (r[:,0]<=1).all() for r in v)
    assert all(np.allclose(r[:,0],np.maximum(r[:,1]-r[:,2]-1.e-9,0.),atol=1e-12) for r in v)
    X=np.concatenate([(r[:,0]-r[:,4])*(40000*w/len(r)) for w,r in zip(W,u)])
    Y=np.concatenate([r[:,0]*(4000*w/len(r)) for w,r in zip(W,v)])
    def log_first(m):
        return np.log1p(.15*(m-C-X)).sum()
    boost=np.log1p(1.5*Y).sum()
    def upper(alpha,extra):
        lo,hi=0.,1.5
        for _ in range(80):
            m=(lo+hi)/2
            if log_first(m)+extra>=-np.log(alpha):hi=m
            else:lo=m
        return hi
    lo,hi=0.,.06249999
    for _ in range(80):
        m=(lo+hi)/2
        if np.log1p(16*(Y-m)).sum()>=-np.log(.005):lo=m
        else:hi=m
    u1=upper(.05,0.)
    joint=upper(.05,boost)
    alt=upper(.045,0.)-lo
    def cap(b):
        return (b-L[2]*.61-L[1]*.35)/L[0]
    def se(r):
        return np.linalg.norm([w*s.std(ddof=1)/np.sqrt(len(s)) for w,s in zip(W,r)])
    s1=se([r[:,0]-r[:,4] for r in u]);s2=se([r[:,0] for r in v])
    info=dict(n_base=len(X),n_extra=len(Y),necessary=T,base_mean=X.mean()+C,base_se=s1,base_upper95=u1,base_max_A=cap(u1),gain=Y.mean(),gain_se=s2,gain_lower=lo,
        mean=X.mean()+C-Y.mean(),se=np.hypot(s1,s2),failures=sum(r[:,5].sum() for r in v),boost=boost,log_e=log_first(T)+boost,upper95=joint,
        max_A=cap(joint),margin=T-joint,alternate_upper95=alt,alternate_max_A=cap(alt))
    for k,z in info.items():print(k,round(z,10))
    with open('fine/summary.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(info));w.writeheader();w.writerow(info)
if __name__=='__main__':main()
