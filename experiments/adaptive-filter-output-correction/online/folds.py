"""Group disjoint, otherwise weak, Gaussian bridge scores. All weights fixed using outside blocks only."""
import numpy as np
from bridge import fit
from direction import *
@lru_cache(maxsize=4096)
def cap(n,delta):
    assert n>=3 and 0<delta<.5
    # Integral of the uniform sphere's first coordinate bounded using t/x >= 1.
    c=math.lgamma(n/2)-math.lgamma((n-1)/2)-.5*math.log(math.pi)-math.log(n-1)
    lo=0.;hi=1.
    for _ in range(50):
        x=(lo+hi)/2
        if c-math.log(x)+.5*(n-1)*math.log1p(-x*x)>math.log(delta):lo=x
        else:hi=x
    return hi
def cone(e,p,q):
    # p dot v <= sqrt(v' diag(q) v); p, q, e already flattened.
    # Return a sound lower bound on ||e-v||. Each trial t is independently valid.
    s=float(q.max())
    cp=p@e
    if s<=0 or cp<=0 or cp*cp<=q@(e*e):return 0.
    if np.min(q)==s:
        P=p@p
        if P<=s:return 0.
        return max(0.,(cp*math.sqrt(P-s)-math.sqrt(s*max(0.,P*(e@e)-cp*cp)))/P)
    f=q/s;z=e*p;g=e*e*f;h=p*p
    def obj(t):
        d=1./(1-t*f)
        return t*((z@d)**2/(s+t*(h@d))-g@d)
    l=0.;r=1.
    for _ in range(14):
        a=(r-l)/3
        if obj(l+a)<obj(r-a):l+=a
        else:r-=a
    return math.sqrt(max(0.,obj((l+r)/2)))
def polar(a,x):
    # Orthogonal circulant of a, with zero frequencies replaced by 1.
    f=np.fft.rfft(a,len(x));u=np.ones_like(f)
    np.divide(f,np.abs(f),out=u,where=np.abs(f)>0)
    return np.fft.irfft(u*np.fft.rfft(x),len(x))[len(a)-1:]
def generate(z,d,y,b,*,q=8,n=4096,m=32,train=256,gap=32,stride=64,delta=None):
    alpha=weights(q) if delta is None else delta
    rs=rho_set(z[-n:],.10*alpha)
    segs=[];offset=len(z)-n
    for l in range(offset,len(z)-b+1,stride):
        r=l+b;t=l-m+1;s=r+gap
        if t<1 or s>len(z):continue
        prev=fit(z,d,t-train,train,m)
        after=fit(z,d,s+m-2,train,m)
        if prev is None or after is None:continue
        a=after-prev
        size=np.linalg.norm(a)
        rel=size/(1.e-16+np.linalg.norm(prev)+np.linalg.norm(after))
        x=z[t:s];lag=z[t-1:s-1]
        e=d[l:r]-y[l:r]
        mask=(np.arange(l,r)>=offset+m-1).astype(float)
        vals=[]
        for rho in rs:
            xi=x-rho*lag
            p=polar(a,xi[:-gap])
            vals.append((p,xi@xi))
        segs.append((l-offset,e,mask,size,rel,vals))
    return rs,segs
def evalfold(rs,segs,P,b,*,q=8,n=4096,m=32,train=256,gap=32,stride=64,delta=None,decay=0.,keep=None,shape=1.,center=0.,relative=False,prior=0.9):
    assert P%stride==0 and P>=b+2*m-2+gap+train
    alpha=weights(q) if delta is None else delta
    summary=[];pruned=0
    for phase in range(0,min(n,P),stride):
        group=[h for h in segs if (h[0]-phase)%P==0]
        if not group:continue
        # Training within this group uses only reference values outside all held-out innovations.
        if keep:group=sorted(group,key=lambda x:x[4 if relative else 3],reverse=True)[:keep]
        k=len(group)
        dim=k*(b+m-1+gap-1)
        c=cap(dim,prior*alpha/(min(n,P)//stride))+max(map(abs,rs))**gap
        if c>=1:continue
        e=np.concatenate([t[1] for t in group])
        sizes=np.array([t[4 if relative else 3] for t in group])
        if not sizes.max()>0:continue
        amp=(sizes/sizes.max())**shape if shape else np.ones(k)
        ramp=np.exp(-np.abs(np.arange(b)-center)/decay) if decay else np.ones(b)
        w=np.concatenate([t[2]*a*ramp for t,a in zip(group,amp)])
        ends=[]
        for j in range(2):
            pp=np.concatenate([t[-1][j][0] for t in group])*w
            sq=sum(t[-1][j][1] for t in group)
            ends.append(cone(e,pp,c*c*sq*w*w))
        summary.append((phase,min(ends)))
    return summary
def value(scores,n=4096,m=32):
    return max((s for j,s in scores),default=0.)/math.sqrt(n-m+1)
