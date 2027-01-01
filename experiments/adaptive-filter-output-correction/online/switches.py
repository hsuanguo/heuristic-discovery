"""Deterministic tracking bounds for a piecewise-constant FIR. No noise or observed target is needed."""
from dataclasses import dataclass
import math
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

def xy(u,y,m):
    u=np.asarray(u,float);y=np.asarray(y,float)
    if u.ndim!=1 or y.shape!=u.shape or not np.isfinite(u).all() or not np.isfinite(y).all():
        raise ValueError('u and y must be finite one-dimensional series of equal length')
    if type(m)!=int or not 1<=m<=len(u):raise ValueError('invalid tap count')
    return sw(u,m)[:,::-1].copy(),y[m-1:]

def cost(X,y):
    if not y.size:return 0.
    z=y-X@np.linalg.lstsq(X,y,rcond=None)[0]
    return float(z@z)

def prefix(X,y):
    """All prefix RSS. Fast blocked recursive least squares in real arithmetic.
    Near rank loss uses direct fitting. The certificate is mathematical, not interval arithmetic.
    """
    n,m=X.shape
    p=np.zeros(n+1);init=min(m,n)
    # The first m rows of a generic lag matrix are independent, hence RSS zero.
    if np.linalg.cond(X[:init])>=1e7:
        for i in range(1,init+1):p[i]=cost(X[:i],y[:i])
    block=m
    G=X[:init].T@X[:init];a=X[:init].T@y[:init]
    for t in range(init,n,block):
        x=X[t:t+block];v=y[t:t+block];b=len(x)
        try:
            C=np.linalg.cholesky(G)
            if np.linalg.cond(C)>1e5:raise np.linalg.LinAlgError('poor excitation')
            Z=np.linalg.solve(C,x.T)
            r=v-Z.T@np.linalg.solve(C,a)
            z=np.linalg.solve(np.linalg.cholesky(np.eye(b)+Z.T@Z),r)
            p[t+1:t+b+1]=p[t]+np.cumsum(z*z)
        except np.linalg.LinAlgError:
            for j in range(t+1,t+b+1):p[j]=cost(X[:j],y[:j])
        G+=x.T@x;a+=x.T@v
    return p

def single(u,y,m):
    """Return the RMS optimum for each possible cut, including either endpoint."""
    X,z=xy(u,y,m)
    v=prefix(X,z)+prefix(X[::-1],z[::-1])[::-1]
    return np.sqrt(v/len(z))
def boundaries(n,cell,start=0):
    return np.unique(np.r_[0,np.arange(start,n,cell),n]).astype(int)
def grid(X,y,edges):
    # All segment costs from prefix sums of augmented Gram matrices.
    m=X.shape[1]
    H=np.column_stack([X,y])
    k=len(edges)-1
    big=np.zeros((k+1,m+1,m+1))
    for t,(a,b) in enumerate(zip(edges,edges[1:])):
        big[t+1]=big[t]+H[a:b].T@H[a:b]
    lo,hi=np.triu_indices(k+1,1)
    W=big[hi]-big[lo]
    G=W[:,:m,:m];v=W[:,:m,m]
    n=edges[hi]-edges[lo]
    out=np.zeros((k+1,k+1))
    # Fast screen by Cholesky. Rows that have too little excitation are refit by SVD.
    which=np.nonzero(n>m)[0]
    good=np.zeros(len(n),dtype=bool)
    if len(which):
        ok=which[np.linalg.cond(G[which])<1.e9]
        good[ok]=True
        if len(ok):
            w=np.linalg.solve(G[ok],v[ok,:,None])[:,:,0]
            a=W[ok,m,m]-np.sum(v[ok]*w,axis=1)
            out[lo[ok],hi[ok]]=np.maximum(0.,a)
            # Evaluate possible interpolants directly to avoid taking a square root of cancellation noise.
            good[ok[a<=1.e-10*big[-1,m,m]]]=False
    for t in np.flatnonzero(~good):
        l=edges[lo[t]];r=edges[hi[t]]
        out[lo[t],hi[t]]=cost(X[l:r],y[l:r])
    return out

def optimize(C,budget):
    # A breakpoint inside a cell can corrupt that cell's single-model fit.
    # Only that cell is erased. All retained cells in a common run must share a model.
    d=len(C)
    exact=C[0].copy()
    relaxed=exact.copy()
    lower=[relaxed[-1]];upper=[exact[-1]]
    clean=np.where(np.triu(np.ones((d,d),bool)),C,np.inf)
    for _ in range(budget):
        exact=np.min(exact[:,None]+clean,axis=0)
        relaxed=np.minimum(relaxed,np.min(relaxed[:-1,None]+clean[1:],axis=0))
        lower.append(relaxed[-1]);upper.append(exact[-1])
    return np.array(lower),np.array(upper)

@dataclass
class Profile:
    lower:np.ndarray
    upper:np.ndarray
    def bound(self,changes,defect=0.):
        if type(changes)!=int or not 0<=changes<len(self.lower) or not math.isfinite(defect) or defect<0:
            raise ValueError('invalid budget')
        return max(0.,self.lower[changes]-defect)
    def necessary(self,tolerance,defect=0.):
        if not (np.isfinite(tolerance) and np.isfinite(defect)) or min(tolerance,defect)<0:
            raise ValueError('invalid tolerance')
        # If the value exceeds the explored budget, the bound means "at least budget+1".
        return int(np.sum(self.lower>tolerance+defect))

def profile(u,y,m=32,changes=8,cell=128,offsets=(0,),exact_one=True):
    if type(cell)!=int or cell<1 or type(changes)!=int or changes<0:raise ValueError('invalid cost grid')
    X,z=xy(u,y,m);n=len(z)
    if not offsets or any(type(s)!=int or not 0<=s<cell for s in offsets):raise ValueError('invalid grid')
    lo=np.zeros(changes+1);hi=np.full(changes+1,np.inf)
    for shift in offsets:
        a,b=optimize(grid(X,z,boundaries(n,cell,shift)),changes)
        lo=np.maximum(lo,a);hi=np.minimum(hi,b)
    lo=np.sqrt(lo/n);hi=np.sqrt(hi/n)
    if exact_one and changes:
        exact=single(u,y,m).min()
        lo[1]=hi[1]=exact
        hi=np.minimum.accumulate(hi)
    return Profile(lo,hi)
def trim(u,y,m,changes,cell):
    X,z=xy(u,y,m)
    v=sorted((cost(X[i:i+cell],z[i:i+cell]) for i in range(0,len(z),cell)),reverse=True)
    return math.sqrt(sum(v[changes:])/len(z))
