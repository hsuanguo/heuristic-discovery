"""Delayed robust correction. An unfinished projection still gives a certified action.
Only the reference design and original output vector appear in the optimizer.
"""
from dataclasses import dataclass
import numpy as np
import math
from delay import valid,Action
@dataclass
class Certificate:
    upper:float   # Upper on DISTANCE TO THE CLASS, not an upper bound on the unknown loss.
    step:Action
    atoms:int
    iteration:int
def optimize(A,y,w):
    # Fully correct a convex combination by walking toward the minimum on the
    # current affine space and dropping the first coefficient that reaches zero.
    J=np.arange(len(w))
    G=A.T@A;h=A.T@y
    for _ in range(len(J)):
        if len(J)==1:return J,np.ones(1)
        B=G[np.ix_(J,J)]
        q=np.block([[B,np.ones((len(J),1))],[np.ones((1,len(J))),np.zeros((1,1))]])
        rhs=np.r_[h[J],1.]
        try:a=np.linalg.solve(q,rhs)[:-1]
        except np.linalg.LinAlgError:a=np.linalg.lstsq(q,rhs,rcond=None)[0][:-1]
        if np.min(a)>=-1.e-11:
            a=np.maximum(a,0);return J,a/a.sum()
        bad=np.flatnonzero(a<0)
        drop=bad[np.argmin(w[bad]/(w[bad]-a[bad]))]
        f=w[drop]/(w[drop]-a[drop])
        w=np.maximum(0.,np.delete(w+f*(a-w),drop))
        w/=w.sum()
        J=np.delete(J,drop)
    return J,w

def path(X,y,variation,iterations=64,*,defect=0.,tolerance=.0001):
    """Yield sharper lower and upper bounds as exchanges are made.
    Defect is optional L2 error per sqrt(n) in the clean model. Precision is floating point.
    """
    V=valid(variation);eta=valid(defect);tol=valid(tolerance)
    X=np.ascontiguousarray(X,dtype=float);y=np.asarray(y,float)
    if X.ndim!=2 or not X.size or y.shape!=(len(X),) or not np.isfinite(X).all() or not np.isfinite(y).all():
        raise ValueError('finite nonempty design and outputs required')
    if type(iterations)!=int or iterations<0:raise ValueError('nonnegative iterations required')
    n=len(y);root=math.sqrt(n)
    # Use a rank-revealing basis so the primal upper path is feasible also for rank deficient designs.
    Q,s,_=np.linalg.svd(X,full_matrices=False)
    Q=np.ascontiguousarray(Q[:,s>np.finfo(float).eps*max(X.shape)*s[0]])
    def project(u):return u-Q@(Q.T@u)
    b=project(y)
    A=np.zeros((n,1));coef=np.ones(1)
    peak=Action(y.copy(),0.,0.,0.,0.,0.)
    high=math.inf
    for step in range(iterations+1):
        rr=b-A@coef
        high=min(high,max(0.,float(np.linalg.norm(rr))/root-eta))
        # A repeated projection reduces arithmetic drift.
        rr=project(rr);norm=float(np.linalg.norm(rr))
        if norm<=1.e-12*(1+np.linalg.norm(y)) or n<=1:
            yield Certificate(high,peak,len(coef),step);break
        u=rr/norm
        Z=np.cumsum((u[:,None]*X)[::-1],axis=0)[:-1]
        value=np.einsum('ij,ij->i',Z,Z);at=int(np.argmax(value))
        j=n-1-at;c=math.sqrt(value[at])
        a=float(u@y);gain=max(0.,a-V*c-eta*root)
        if gain>peak.rms_lower*root:
            peak=Action(y-u*gain,gain/root,gain*gain,gain*gain,gain*c,gain*a)
        yield Certificate(high,peak,len(coef),step)
        if high-peak.rms_lower<=tol or c==0 or V==0 or step==iterations:break
        # A unit variation atom is a single tap-vector jump at the largest suffix.
        z=np.zeros(n);z[j:]=X[j:]@(Z[at]*(V/c))
        A=np.column_stack([A,project(z)])
        J,coef=optimize(A,b,np.r_[coef,0.])
        if J[-1]!=A.shape[1]-1:break
        A=np.ascontiguousarray(A[:,J])
def correct(X,y,variation,iterations=64,**kw):
    result=None
    for result in path(X,y,variation,iterations,**kw):pass
    return result
