"""A precommitted, orthogonal reference witness. Only the past is used to choose amplitudes and directions."""
from folds import cap,cone,polar
from bridge import fit
from direction import *
def rolling(z,n):
    r=np.cumsum(np.r_[0.,z])
    return r[n:]-r[:-n]
def align(u,d,y,n=4096,m=32,train=256,k=3,history=1,band=80):
    # Use completed frames. Align a step template to a local increase in residual energy.
    T=len(u)
    if T<2*n:return []
    count=min(history,(T-n)//n)
    err=(d[-(count+1)*n:]-y[-(count+1)*n:])**2
    energy=err[n:].reshape(count,n).mean(axis=0)
    doubled=np.tile(energy,3)
    h=rolling(doubled,band)
    score=h[n:2*n]-h[n-band:2*n-band]
    if score.max()<=0:return []
    result=[]
    limit=score.max()*.06
    for _ in range(k):
        j=int(np.argmax(score))
        if score[j]<limit:break
        suppress=np.arange(j-train-2*m,j+train+2*m+1)%n
        score[suppress]=-np.inf
        directions=[]
        for lag in range(1,count+2):
            i=T-lag*n+j
            left=fit(u,d,i-train,train,m);right=fit(u,d,i,train,m)
            if left is not None and right is not None:
                directions.append(right-left)
        if not directions:continue
        a=np.mean(directions,axis=0)
        size=np.linalg.norm(a)
        if size>0:result.append((j,a,size))
    return result
def prepare(events,n,m,B=160,style='raw',delay=0,decay=0.,weight=1.):
    # Select disjoint sets of innovations. Overlapping forecast supports are discarded.
    keep=[];mask=np.zeros(n,bool)
    for center,coef,size in events:
        i=max(center+delay,m-1)
        j=min(center+B+delay,n)
        if j-i<m//2 or mask[i-m+1:j].any() or size<=0:continue
        mask[i-m+1:j]=True
        a=coef.copy()
        if style=='low':a=np.convolve(a,.6**np.arange(12))[:m]
        if style=='pre':a=a-.6*np.r_[a[1:],0.]
        ramp=np.exp(-(np.arange(i,j)-center-delay)/decay) if decay else np.ones(j-i)
        keep.append((i,j,a,(size**weight)*ramp))
    return keep
def check(z,e,past,plan,m,q,delta=None):
    if not plan:return 0.
    n=len(z)
    if delta is None:delta=weights(q)
    rs=rho_set(z,.1*delta)
    beta=cap(n,.9*delta)
    x=np.r_[past,z[:-1]]
    values=[]
    y=np.concatenate([e[i:j] for i,j,a,w in plan])
    w=np.concatenate([w for i,j,a,w in plan])
    for r in rs:
        b=z-r*x
        p=np.concatenate([polar(a,b[i-m+1:j]) for i,j,a,v in plan])*w
        d=beta**2*(b@b)*(w*w)
        values.append(cone(y,p,d))
    return min(values)/math.sqrt(n-m+1)
