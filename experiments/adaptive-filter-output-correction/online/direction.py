"""Spherical reference checks. Fixed finite windows; no pilots and no assumed disturbance law."""
import math
from functools import lru_cache
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
def rho_set(u,delta):
    # Marginal law of a normalized stationary AR(1) path.
    n=u.size
    a=u[1:-1]@u[1:-1]
    b=u[1:]@u[:-1]
    c=u@u
    if a<=0 or c<=0:return -1.,1.
    x=np.arange(-63,64)/64
    z=.5*np.log1p(-x*x)-n/2*np.log((a*x-2*b)*x+c)
    center=z.max()
    target=np.exp((-2/n)*(center+math.log(np.exp(z-center).mean()*delta)))
    r=b/a
    h=math.sqrt(max(0.,(target-c+b*r)/a))
    if r-h>=1. or r+h<=-1.:return -1.,1.
    return max(-1.,r-h),min(1.,r+h)
@lru_cache(maxsize=512)
def angular(n,m,delta):
    """sqrt beta upper quantile for even m by a positive sum."""
    assert m%2==0 and 0<m<n and 0<delta<1
    b=(n-m)*.5
    lo,hi=0.,1.
    for _ in range(56):
        x=(lo+hi)/2
        if x==1:break
        s=t=1.
        for k in range(1,m//2):
            t*=x*(b+k-1)/k
            s+=t
        if math.log(s)+b*math.log1p(-x)>math.log(delta):lo=x
        else:hi=x
    return math.sqrt(hi)
def weights(q,beta=.05):
    return beta/(q*(q+1))
def pieces(u,e,b,m):
    # e represents all residual samples, first m-1 unused. A v at row i uses v_i,...,v_{i+m-1}.
    assert len(u)%b==0
    for i in range(0,len(u),b):
        l=max(m-1,i)
        r=i+b
        yield u[l-1:r-m+1],e[l:r]
def bestcone(ab,w,p,c,sv,ev):
    # distance from e to the one-direction cone using its trust-region dual.
    # ab is the precomputed eigendecomposition of A A', p=<b,A e>. See THEORY.
    vals,U=ab
    if p<=c*np.linalg.norm(ev) or vals[-1]<=0:return 0.
    g=U.T@w
    # Work with projected coordinates in range(A^T), avoid a small singular value division.
    h=U.T@ev
    a=vals/vals[-1]
    def obj(t):
        d=1/(1-t*a)
        return t/vals[-1]*(((g*d)@h)**2/(c*c+t*(g*d)@(a*g))-((h*d)@h))
    lo,hi=0.,1.
    for _ in range(20):
        s=(hi-lo)/3
        if obj(lo+s)<obj(hi-s):lo+=s
        else:hi-=s
    return math.sqrt(max(0.,obj((hi+lo)/2)))
def angle_try(s,e,m,delta,rs,full=False):
    v,w=s[:-1],s[1:]
    D=sw(e,m).copy()
    assert w.size==D.shape[0]
    tau=angular(w.size,m,delta)
    t=w-(.5*sum(rs))*v
    G=D.T@D
    if G.trace()==0:return 0.,0.,0.,tau,0.
    a=np.linalg.solve(G+np.eye(m)*(G.trace()*1e-10),D.T@t)
    r=D@a
    nr=np.linalg.norm(r)
    if not nr:return 0.,0.,0.,tau,0.
    peak=t@r/(np.linalg.norm(t)*nr)
    # d(p) >= (p'e-c||Ae||)/(||p||+c||A||) for each possible rho
    # p'e-c||Ae|| concave and denominator convex, use endpoints.
    op=np.abs(np.fft.rfft(a,len(e))).max()
    nom=math.inf;raw=math.inf
    for rho in rs:
        z=w-rho*v
        c=tau*np.linalg.norm(z)
        dot=z@r
        adj=np.convolve(z,a)
        value=max(0.,dot-c*nr)
        nom=min(nom,value/(np.linalg.norm(adj)+c*op))
        raw=min(raw,value/max(1.e-20,np.linalg.norm(adj)))
    if not full or nom<=0:return nom,nom,raw,tau,peak
    # For the whole rho interval, a conservative perturbation envelope at its center.
    # |(w-rho v)'A x| <= cmax||Ax|| implies |t'A x| <= (cmax+h||v||)||Ax||.
    cmax=tau*max(np.linalg.norm(w-k*v) for k in rs)
    c=cmax+np.linalg.norm(v)*(rs[1]-rs[0])*.5
    lag=np.correlate(a,a,'full')[m-1:]
    T=np.zeros((t.size,t.size))
    for j,z in enumerate(lag):
        i=np.arange(t.size-j);T[i,i+j]=z;T[i+j,i]=z
    dual=bestcone(np.linalg.eigh(T),t,t@r,c,None,r)
    return nom,max(nom,dual),raw,tau,peak
