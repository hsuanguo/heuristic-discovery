"""Recompute the mixture certificate statistic from records, with NumPy only."""
import numpy as np, math, csv, hashlib
from pathlib import Path
W=np.array([3.,2.4,.975])*np.log([22.,2.5,3.])
W/=W.sum()
L=np.array([2.025,1.425,.975])*np.log([22.,2.5,165.]);L/=L.sum()
T=L@np.array([.84,.35,.61])
spans=[(.075,1.65),(.03,.075),(.01,.03)]
def exact(a,b,t):
    # Integral of Pr(max(.002,sigma*Z)<d^2/t) against d log(d)
    l=max(a,math.sqrt(t*.002)); r=min(b,math.sqrt(t*.1))
    p=max(0,math.log(b/max(a,math.sqrt(t*.1))))
    def F(d):
        x=d*d/t;z=math.log(x/.002)
        return (z*z/4+z/40-(x/.1)**20/800)/math.log(50)
    if r>l:p+=F(r)-F(l)
    return p/math.log(b/a)
def cv(a,b):
    return .18*exact(a,b,1)+.22*exact(a,b,4)+.21*exact(a,b,16)+.09*max(0,math.log(b/max(a,.2)))/math.log(b/a)-.14*2*math.asin(.25)/math.pi
old_cv=cv
def cv(a,b):
    t=[exact(a,b,v) for v in [.5,1,2,8,16]]
    return old_cv(a,b)+.08*sum(t[:3])-.05*t[3]-.19*t[4]-.1/3*(t[0]-t[3])+.10*2*math.asin(.25)/math.pi*t[4]+.05*math.log(3)/math.log(115)*(1-t[3])
C=W@np.array([cv(*s) for s in spans])
def validate():
    for row in Path('lock.sha256').read_text().splitlines():
        ref,name=row.split()
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==ref,name
def summary():
    validate()
    z=np.load('out/bound.npz');tasks=z['jobs'];data=z['records']
    assert tasks.tolist()==[[k,691200000+100000*k+j,100,262144] for k,nb in enumerate([273,81,46]) for j in range(nb)]
    assert data.shape==(400,100,8) and np.isfinite(data).all()
    pieces=[data[tasks[:,0]==h].reshape(-1,8) for h in range(3)]
    N=sum(map(len,pieces))
    X=np.concatenate([(r[:,0]-r[:,4])*(N*w/len(r)) for w,r in zip(W,pieces)])
    assert all(-.24000001<=r[:,4].min() and r[:,4].max()<=1.10000001 for r in pieces)
    def logcapital(m):
        return np.log1p(.15*(m-X)).sum()
    a,b=-1.,2.
    for j in range(90):
        u=(a+b)/2
        if logcapital(u)>np.log(20):b=u
        else:a=u
    R=W@np.array([r.mean(0) for r in pieces])
    mu=X.mean()+C;upper=b+C
    assert abs(R[0]-R[4]+C-mu)<1e-11
    rawse=np.linalg.norm([w*r[:,0].std(ddof=1)/np.sqrt(len(r)) for w,r in zip(W,pieces)])
    cvse=np.linalg.norm([w*(r[:,0]-r[:,4]).std(ddof=1)/np.sqrt(len(r)) for w,r in zip(W,pieces)])
    var=dict(n=N,K=262144,necessary=T,w_mix=L[0],w_sub=L[1],w_broad=L[2],raw_est=R[0],cv_expect=C,cv_obs=R[4],cv_est=mu,raw_se=rawse,cv_se=cvse,upper95=upper,margin=T-upper,log_e_value=logcapital(T-C),failure=int(data[:,:,5].sum()),max_original=(upper-L[2]*.61-L[1]*.35)/L[0],max_sub=(upper-L[0]*.84-L[2]*.61)/L[1],max_broad=(upper-L[0]*.84-L[1]*.35)/L[2])
    for k,v in var.items():print(k,round(v,9))
    with open('out/bound.csv','w',newline='') as f:
        d=csv.DictWriter(f,fieldnames=list(var));d.writeheader();d.writerow(var)
    return var
if __name__=='__main__':summary()
