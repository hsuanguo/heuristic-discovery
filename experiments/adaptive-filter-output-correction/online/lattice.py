"""Exact arithmetic for m+1 FIR output rows, integer inputs, an unrestricted starting FIR.
One or more switches allowed, with total Euclidean variation <= V. V=0 gives a constant FIR.
No noise model, microphone, observed label, reference distribution or calibration is needed.
Quantized outputs are dyadic multiples of the original count. No saturation is applied.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from math import gcd,lcm,sqrt
from operator import index

def integer(a):
    if isinstance(a,bool):raise ValueError('integer required')
    return int(index(a))

def rational(a):
    if isinstance(a,(float,bool)):raise ValueError('use a rational, integer or decimal string')
    z=F(a)
    if z<0:raise ValueError('nonnegative value required')
    return z

def _null(X):
    """Primitive integer vector orthogonal to X, or None if the columns are dependent."""
    m=len(X)-1
    Z=[list(row) for row in zip(*X)]
    prev=1
    perm=list(range(m+1))
    for k in range(m):
        j=next((j for j in range(k,m+1) if Z[k][j]),None)
        if j is None:return None
        if k!=j:
            perm[k],perm[j]=perm[j],perm[k]
            for row in Z:row[k],row[j]=row[j],row[k]
        piv=Z[k][k]
        for i in range(k+1,m):
            for j in range(k+1,m+1):
                z,rem=divmod(Z[i][j]*piv-Z[i][k]*Z[k][j],prev)
                if rem:raise ArithmeticError('invalid exact elimination')
                Z[i][j]=z
            Z[i][k]=0
        prev=piv
    a=[F(0)]*m+[F(1)]
    for i in range(m-1,-1,-1):
        a[i]=-sum(a[j]*Z[i][j] for j in range(i+1,m+1))/Z[i][i]
    den=lcm(*(x.denominator for x in a))
    B=[0]*(m+1)
    for i,j in enumerate(perm):B[j]=int(a[i]*den)
    g=gcd(*B)
    return tuple(k//g for k in B)

def _two_roots(a,b,c,strict):
    """Compare a to sqrt(b)+sqrt(c), using nonnegative rational squares."""
    if a<0:return False
    h=a*a-b-c
    if h<0:return False
    return h*h>4*b*c if strict else h*h>=4*b*c

@dataclass(frozen=True)
class Change:
    output:tuple
    energy:F
    steps:int
    bits:int

@dataclass(frozen=True)
class Witness:
    baseline:tuple
    direction:tuple             # primitive and signed so that q >= 0
    q:int
    r:int                       # squared norm
    j2:int                      # largest squared suffix norm
    V:F
    @property
    def charge2(self):return self.V**2*self.j2
    @property
    def critical_variation_squared(self):
        return F(self.q**2,self.j2) if self.j2 else None
    def exceeds(self,threshold=0):
        """Is the exact guaranteed RMS strictly greater than the threshold?"""
        rate=rational(threshold)
        return _two_roots(self.q,self.charge2,rate**2*self.r*len(self.baseline),True)
    def rms_display(self):
        """Display for modest magnitudes only. All decisions use exact arithmetic."""
        if not self.exceeds():return 0.
        # Rationalize the difference before converting to a float.
        return float(self.q**2-self.charge2)/(self.q+sqrt(self.charge2))/sqrt(self.r*len(self.baseline))
    def _fits(self,k,bits,strict_gain=False):
        # Strong requires gain >= correction energy. Weak here asks for strictly positive gain.
        gap=self.q-F(self.r*k,1<<(bits+int(strict_gain)))
        return _two_roots(gap,self.charge2,F(0),strict_gain)
    def min_bits(self,*,strict_gain=False):
        """Smallest p >= 0 permitting an edit, or None. Default needs the energy guarantee."""
        if not self.exceeds():return None
        p=0
        while not self._fits(1,p,strict_gain):p+=1
        return p
    def edit(self,bits=0):
        """Largest safe multiple of the primitive direction, with no clipping or rounding."""
        p=integer(bits)
        if p<0:raise ValueError('fractional bits must be nonnegative')
        den=1<<p
        l=0;h=(self.q*den)//self.r+1
        while l+1<h:
            k=(l+h)//2
            if self._fits(k,p):l=k
            else:h=k
        step=F(l,den)
        return Change(tuple(b-step*a for b,a in zip(self.baseline,self.direction)),self.r*step**2,l,p)

def witness(X,b,variation=0):
    """X contains exactly m+1 rows of m integers. No change is proposed at rank loss."""
    V=rational(variation)
    X=tuple(tuple(map(integer,t)) for t in X)
    b=tuple(map(integer,b))
    m=len(b)-1
    if m<1 or len(X)!=len(b) or any(len(t)!=m for t in X):raise ValueError('need m+1 rows by m')
    a=_null(X)
    if a is None:return None
    q=sum(t*z for t,z in zip(a,b))
    if q<0:a=tuple(-x for x in a);q=-q
    s=[0]*m;j2=0
    for k in range(m,0,-1):
        s=[p+a[k]*z for p,z in zip(s,X[k])]
        j2=max(j2,sum(p*p for p in s))
    if any(t+a[0]*z for t,z in zip(s,X[0])):raise ArithmeticError('null space violation')
    return Witness(b,a,q,sum(t*t for t in a),j2,V)

class Packet:
    """Release disjoint corrected intervals or a single unchanged value. Delay <= m samples.
    A certified reduction applies to completed releases only, not part of a release.
    finish() passes through a short incomplete tail and closes the stream.
    """
    def __init__(self,m,variation=0,bits=0):
        self.m=integer(m);self.V=rational(variation);self.bits=integer(bits)
        if self.m<1 or self.bits<0:raise ValueError('invalid size')
        self.x=(0,)*self.m
        self.X=[];self.b=[];self.energy=F(0);self.closed=False
    def step(self,sample,baseline):
        if self.closed:raise ValueError('stream closed')
        u,b=integer(sample),integer(baseline)
        self.x=(u,)+self.x[:-1]
        self.X.append(self.x);self.b.append(b)
        if len(self.b)<=self.m:return ()
        w=witness(self.X,self.b,self.V)
        if w is not None:
            edit=w.edit(self.bits)
            if edit.steps:
                self.X.clear();self.b.clear();self.energy+=edit.energy
                return edit.output
        self.X.pop(0)
        return (F(self.b.pop(0)),)
    def finish(self):
        out=tuple(map(F,self.b))
        self.b.clear();self.X.clear();self.closed=True
        return out
