"""No calibration. A delayed, deterministic postfilter for arbitrary reference and interference.
Track the error of the original baseline, never feed the postfilter back into the learner.
"""
from dataclasses import dataclass
import math
import numpy as np

def valid(v):
    if not math.isfinite(v) or v<0:raise ValueError('finite nonnegative variation required')
    return float(v)

def cell(X,y):
    # Direction(s) orthogonal to the constant FIR. Use all columns of reduced Q:
    # if the design is rank deficient, removing extra directions remains conservative.
    y=np.asarray(y,float);X=np.asarray(X,float)
    if X.ndim!=2 or y.shape!=(len(X),) or not (X.size and np.isfinite(X).all() and np.isfinite(y).all()):
        raise ValueError('finite matrix and one baseline output per row required')
    if len(X)<=X.shape[1]:return np.zeros_like(y),0.,0.
    Q=np.linalg.qr(X,mode='reduced')[0]
    r=y-Q@(Q.T@y)
    # Reorthogonalization reduces roundoff for nearly exact fits.
    r-=Q@(Q.T@r)
    g=float(np.linalg.norm(r))
    if g<=1.e-12*(1+np.linalg.norm(y)):return np.zeros_like(y),0.,0.
    a=r/g
    g=float(a@y)
    if g<=0:return np.zeros_like(y),0.,0.
    # A constant offset cancels. Do not count changes at the boundaries.
    mags=np.cumsum((a[:,None]*X)[::-1],axis=0)[:-1]
    c=float(np.linalg.norm(mags,axis=1).max(initial=0.))
    return a,g,c

def shrink(g,c,V):
    """Projection residual of g from a weighted l1 ball. Fixed coordinates c=0 are exact."""
    g=np.asarray(g,float);c=np.asarray(c,float);V=valid(V)
    if g.ndim!=1 or c.shape!=g.shape or not np.all(np.isfinite(g+c)) or min(np.min(g),np.min(c))<0:
        raise ValueError('nonnegative finite coordinates required')
    if not V:return g.copy()
    free=c>0
    u=g.copy()
    if not free.any():return u
    p=g[free];w=c[free];k=np.argsort(-(p*w))
    # Largest feasible water level determined by active prefixes, including ties.
    level=max(0.,float(np.max((np.cumsum((p/w)[k])-V)/np.cumsum((1/(w*w))[k]))))
    u[free]=np.minimum(p,level/w)
    return u
@dataclass
class Action:
    output:np.ndarray
    rms_lower:float
    gain_lower:float
    energy:float
    price:float
    align:float
    def at(self,variation,defect=0.):
        # Re-evaluate this fixed direction at another total variation and RMS model error.
        V=valid(variation);eta=valid(defect)
        if self.energy==0:return 0.,0.
        k=self.align-V*self.price-eta*math.sqrt(len(self.output)*self.energy)
        return max(0.,k/math.sqrt(self.energy*len(self.output))),2*k-self.energy
class Blocks:
    """One delayed batch. Both subblock length and offset may be chosen after seeing this batch."""
    def __init__(self,X,y,size,offset=0):
        self.y=np.asarray(y,float).copy()
        X=np.asarray(X,float)
        if X.ndim!=2 or not X.size or self.y.shape!=(len(X),) or not np.isfinite(X).all() or not np.isfinite(self.y).all():
            raise ValueError('invalid stream')
        if type(size)!=int or size<1 or type(offset)!=int or not 0<=offset<size:raise ValueError('invalid partition')
        cuts=sorted(set([0,len(X),*range(offset,len(X),size)]))
        self.items=[cell(X[l:r],self.y[l:r]) for l,r in zip(cuts,cuts[1:])]
        self.g=np.array([r[1] for r in self.items]);self.c=np.array([r[2] for r in self.items])
    def apply(self,variation=0.,defect=0.,independent=False):
        V=valid(variation);eta=valid(defect)
        d=np.maximum(0.,self.g-V*self.c) if independent else shrink(self.g,self.c,V)
        # Every direction yields a certificate. Recalculate its support before using it.
        mag=np.linalg.norm(d)
        price=float(np.max(d*self.c))
        reach=float(d@self.g)-V*price
        if mag>0:
            scale=max(0.,min(1.,(reach/mag-eta*math.sqrt(len(self.y)))/mag))
            d=d*scale
        w=np.concatenate([a*k for (a,_,_),k in zip(self.items,d)])
        E=float(d@d);fee=float(np.max(d*self.c));A=float(d@self.g)
        credit=A-V*fee-eta*math.sqrt(E*len(self.y))
        return Action(self.y-w,max(0.,credit/math.sqrt(E*len(self.y))) if E else 0.,
                      2*credit-E,E,fee,A)
def best(X,y,variation,choices,defect=0.):
    candidates=[Blocks(X,y,b,t).apply(variation,defect) for b,t in choices]
    return max(candidates,key=lambda a:a.gain_lower)
class CausalBlocks:
    """Choose each block irreversibly. There is no hold-up beyond the current block.
    'gain_lower' and 'energy' refer only to prefixes of complete blocks.
    """
    def __init__(self,variation):
        self.V=valid(variation);self.H=0.;self.price=0.;self.E=0.;self.count=0
    def update(self,X,y):
        a,g,c=cell(X,y)
        t=g-self.V*c
        root=math.hypot(t,2*math.sqrt(self.H))
        d=min(g,(t+root)*.5 if t>=0 else 2*self.H/(root-t))
        self.E+=d*d
        self.H+=d*(g-d)
        self.price=max(self.price,d*c)
        self.count+=len(y)
        return np.asarray(y,float)-a*d
    @property
    def gain_lower(self):return 2*(self.H-self.V*self.price)+self.E
    @property
    def rms_lower(self):
        return (self.H+self.E-self.V*self.price)/math.sqrt(self.E*self.count) if self.E else 0.
