"""Causal FIR correction with a prefix guarantee.
Pass one immutable calibration to each new stream. See THEORY.md for hypotheses.
"""
import math
import numpy as np

class PrefixGuard:
    def __init__(self,center,inverse,radius,*,variation=0.,energy=0.,bits=14):
        h=np.asarray(center,float).copy();R=np.asarray(inverse,float).copy()
        if h.ndim!=1 or not h.size or not np.isfinite(h).all() or R.shape!=(len(h),len(h)) or not np.isfinite(R).all():
            raise ValueError('finite FIR center and square inverse required')
        if not all(math.isfinite(a) and a>=0 for a in (radius,variation,energy)):
            raise ValueError('finite nonnegative budgets required')
        if type(bits)!=int or not 1<=bits<=30:raise ValueError('1..30 bisections')
        self.center=h;self.A=R.T.copy();self.radius=float(radius)
        self.variation=float(variation);self.energy=float(energy);self.bits=bits
        self.p=np.zeros(len(h));self.w=np.zeros(len(h));self.x=np.zeros(len(h))
        self.width=self.H=self.E=self.support=0.
        self.low=self.p.copy();self.high=self.p.copy()
        self.count=0
    @classmethod
    def from_region(cls,region,**kw):
        if region is None or not np.isfinite(region.radius):raise ValueError('calibration is uninformative; retain baseline')
        return cls(region.estimate,region.inv,region.radius,**kw)
    def step(self,sample,baseline,proposal=None):
        """Input sample and predictions are at the same time. No desired sample is consumed.
        Default proposal is the calibrated center. The delay line starts at zero.
        """
        if not math.isfinite(sample):raise ValueError('nonfinite reference')
        x=self.x.copy();x[1:]=self.x[:-1];x[0]=sample
        return self.row(x,baseline,proposal)
    def row(self,x,baseline,proposal=None):
        """Explicit FIR row, newest first. Use this for nonzero prehistory."""
        x=np.asarray(x,float)
        if x.shape!=self.p.shape or not np.isfinite(x).all():raise ValueError('invalid FIR row')
        mid=float(self.center@x);b=float(baseline)
        s=mid if proposal is None else float(proposal)
        e=mid-b;move=s-b
        if not all(map(math.isfinite,(b,s,move,e,mid))):raise ValueError('invalid prediction')
        a=self.A@x
        def test(k):
            z=b+move*k
            # Always account for the actual rounded change.
            t=z-b;w=self.w+t*a;p=self.p+t*x
            H=self.H+t*(e-t);E=self.E+t*t
            far=np.maximum(self.high-p,p-self.low)
            v2=float(far@far);w2=float(w@w)
            if not all(map(math.isfinite,(z,H,E,v2,w2))):raise ArithmeticError('out of numeric range')
            peak=math.sqrt(v2)
            support=self.radius*math.sqrt(w2)+self.variation*peak+self.energy*math.sqrt(E)
            if not math.isfinite(support):raise ArithmeticError('out of numeric range')
            if H>=support and H-support>=2.e-13*(abs(H)+E+support):
                return z,w,p,H,E,peak,support
            return None
        best=test(1.)
        if best is None and move!=0.:
            l=0.;r=1.
            for _ in range(self.bits):
                k=(l+r)*.5
                maybe=test(k)
                if maybe is None:r=k
                else:best=maybe;l=k
        self.x=x.copy();self.count+=1
        if best is None:return b
        z,self.w,self.p,self.H,self.E,self.width,self.support=best
        self.low=np.minimum(self.low,self.p);self.high=np.maximum(self.high,self.p)
        return z
    @property
    def gain_lower(self):
        return self.E+2*(self.H-self.support)
    def error_lower(self,variation=None,energy=None):
        """Baseline RMS lower bound at ANY post-selected variation and energy budgets."""
        v=self.variation if variation is None else float(variation)
        d=self.energy if energy is None else float(energy)
        if not math.isfinite(v) or not math.isfinite(d) or min(v,d)<0:raise ValueError('invalid budget')
        if self.E<=0:return 0.
        total=self.radius*math.sqrt(float(self.w@self.w))+v*self.width+d*math.sqrt(self.E)
        return max(0.,(self.E+self.H-total)/math.sqrt(self.E*self.count))
    @property
    def allowed_variation(self):
        # At this prefix only. Take the running minimum for a sequence of reported prefixes.
        scale=self.width
        if not scale:return math.inf
        return self.variation+.5*self.gain_lower/scale
