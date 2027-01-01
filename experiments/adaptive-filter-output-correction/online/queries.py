"""Repeated or post-selected comparisons on any design after one FIR calibration."""
import math
import numpy as np
class Queries:
    def __init__(self,center,inverse,radius):
        self.h=np.asarray(center,float).copy()
        self.A=np.asarray(inverse,float).copy()
        self.r=float(radius)
        n=self.h.size
        if n==0 or self.h.shape!=(n,) or self.A.shape!=(n,n) or not np.isfinite(self.h).all() or not np.isfinite(self.A).all() or not math.isfinite(self.r) or self.r<0:
            raise ValueError('invalid calibration')
    @classmethod
    def from_region(cls,region):
        if region is None:raise ValueError('calibration unavailable')
        return cls(region.estimate,region.inv,region.radius)
    def data(self,x,y,defect):
        x=np.asarray(x,float);y=np.asarray(y,float)
        if x.ndim!=2 or len(x)==0 or x.shape!=(y.size,len(self.h)) or y.shape!=(len(x),) or not np.isfinite(x).all() or not np.isfinite(y).all():
            raise ValueError('finite n by m design and n-vector of predictions required')
        if not math.isfinite(defect) or defect<0:raise ValueError('invalid RMS defect')
        return x,y
    def rms(self,x,y,defect=0.):
        """Bounds on RMS error. Optional defect is an RMS allowance for unmodeled clean outputs here."""
        x,y=self.data(x,y,defect)
        B=x@self.A;e=x@self.h-y
        d,V=np.linalg.eigh(B.T@B)
        d=np.maximum(0.,d);g2=(V.T@(B.T@e))**2
        r=self.r
        def bound(sign):
            if r==0 or d[-1]==0:return float(e@e)
            # Lower bound uses sign +1, upper -1. Bracket the multiplier from the feasible side.
            base=0. if sign==1 else float(d[-1])
            lo=base;hi=np.nextafter(base+math.sqrt(float(g2.sum()))/r,math.inf)
            hi=max(hi,base+1.e-14*max(1.,d[-1]))
            for _ in range(50):
                t=(lo+hi)/2
                if t<=base:break
                if np.sum(g2/((sign*d+t)**2))>r*r:lo=t
                else:hi=t
            return max(0.,float(e@e-sign*(np.sum(g2/(sign*d+hi))+hi*r*r)))
        return max(0.,math.sqrt(bound(1)/len(y))-defect),math.sqrt(bound(-1)/len(y))+defect
    def difference(self,x,y,z,defect=0.,variation=0.):
        """MSE(y)-MSE(z) for a chronological design, before any auxiliary selection.
        Uses Euclidean tap variation from the calibrated path, including an initial jump.
        """
        x,y=self.data(x,y,defect)
        _,z=self.data(x,z,defect)
        if not math.isfinite(variation) or variation<0:raise ValueError('invalid variation')
        a=z-y
        p=x.T@a
        amount=float(a@(2*(x@self.h)-z-y))/len(y)
        spent=self.r*np.linalg.norm(self.A.T@p)+defect*math.sqrt(len(y))*np.linalg.norm(a)
        if variation:
            suffix=np.cumsum((x*a[:,None])[::-1],axis=0)
            spent+=variation*np.max(np.linalg.norm(suffix,axis=1))
        tol=float(2*spent/len(y))
        return amount-tol,amount+tol
