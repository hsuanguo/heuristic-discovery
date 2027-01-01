"""Integer prefix guard. Unbounded integer accumulators. Input and baseline use equal physical units per count.
A frozen center c and shape r describe ||W_r^{-1}(h-c/2^B)|| <= k/2^B.
A variation budget in the same coefficient norm is optional. No division or sqrt per sample.
"""
from dataclasses import dataclass
from operator import index
import math
def _asint(x):
    if isinstance(x,bool):raise ValueError('an integer is required')
    try:return int(index(x))
    except TypeError as e:raise ValueError('an integer is required') from e
@dataclass(frozen=True)
class Shape:
    center:tuple
    k:int
    r:int=0
    B:int=20
    P:int=8
    variation:int=0
    def __post_init__(self):
        object.__setattr__(self,'center',tuple(map(_asint,self.center)))
        for key in ('k','r','B','P','variation'):object.__setattr__(self,key,_asint(getattr(self,key)))
        if not self.center or self.k<0 or self.variation<0 or not 1<=self.B<=60 or not 1<=self.P<=30 or abs(self.r)>=1<<self.P:
            raise ValueError('invalid shape')
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def transform(a,r,P):
    return [(x<<P)-r*y for x,y in zip(a,a[1:])]+[a[-1]]
class IntGuard:
    def __init__(self,shape,bits=16):
        self.shape=shape
        self.bits=_asint(bits)
        if not 2<=self.bits<=32:raise ValueError('sample width must be 2..32')
        self.hi=(1<<(self.bits-1))-1;self.lo=~self.hi
        self.x=[0]*len(shape.center)
        self.g=[0]*len(self.x)
        self.factor=(1<<(2*shape.P))-shape.r*shape.r
        self.H=self.T=self.peak=self.E=self.count=0
    def step(self,sample,baseline,proposal=None):
        s=_asint(sample)
        return self.row([s]+self.x[:-1],baseline,proposal)
    def row(self,row,baseline,proposal=None):
        D=self.shape
        b=_asint(baseline);x=list(map(_asint,row))
        if len(x)!=len(self.g) or not all(self.lo<=v<=self.hi for v in [b,*x]):
            raise ValueError('shape mismatch or sample overrange')
        c=_dot(D.center,x)
        y=(c+(1<<(D.B-1)))>>D.B if proposal is None else _asint(proposal)
        y=max(self.lo,min(y,self.hi))
        a=transform(x,D.r,D.P)
        adjust=self.factor-1
        cross=_dot(a,self.g)+adjust*a[-1]*self.g[-1]
        norm=_dot(a,a)+adjust*a[-1]*a[-1]
        delta=y-b
        sign=-1 if delta<0 else 1
        # H / 2^B is sum of corrections times (center prediction minus protected output).
        # T / 2^(2P) is ||W' p||^2. These identities are exact.
        def test(q):
            h=self.H+q*(c-((b+q)<<D.B))
            if h<0:return False
            t=self.T+q*(2*cross+q*norm)
            lhs=h*h<<(2*D.P)
            v=D.variation
            first=(D.k+v)**2*t
            if not v:return lhs>=first
            second=v*v*max(self.peak,t)
            dif=lhs-first-second
            return dif>=0 and dif*dif>=4*first*second
        if not test(delta):
            l=0;r=abs(delta)
            while l+1<r:
                mid=(l+r)>>1
                if test(sign*mid):l=mid
                else:r=mid
            delta=l*sign
        z=b+delta
        self.H+=delta*(c-(z<<D.B))
        self.T+=delta*(2*cross+delta*norm)
        self.peak=max(self.peak,self.T);self.E+=delta*delta
        self.g=[u+delta*v for u,v in zip(self.g,a)]
        self.x=x;self.count+=1
        return z
def _ceil_root(n,d,power):
    # Smallest integer k with k^power d >= n. Used only to install a shape.
    if not n:return 0
    k=1<<max(0,(n.bit_length()-d.bit_length()+power)//power)
    while k**power*d<n:k*=2
    lo=0
    while lo+1<k:
        t=(lo+k)//2
        if t**power*d<n:lo=t
        else:k=t
    return k
def _table(y):
    codes=[float(x).as_integer_ratio() for x in y]
    if not codes:raise ValueError('no coefficients')
    den=max(d for x,d in codes)
    return [x*(den//d) for x,d in codes],den
def _matmul(a,b):
    bt=list(zip(*b))
    return [[_dot(x,y) for y in bt] for x in a]
def enclose(center,inverse,radius,rho,*,B=20,P=8,power=2,variation=0):
    """Enclose the given binary64 ellipsoid exactly, not the unknown real-arithmetic calibration.
    power applies an infinity-norm bound to the power-th matrix power. Setup cost only.
    """
    m=len(center)
    if len(inverse)!=m or any(len(a)!=m for a in inverse) or not math.isfinite(radius) or radius<0:
        raise ValueError('invalid input region')
    if not 1<=B<=60 or not 1<=P<=30 or not 0<power<=4 or not math.isfinite(rho) or abs(rho)>=1.:
        raise ValueError('bad parameter')
    R=1<<P;S=1<<B
    r=max(-R+1,min(R-1,round(R*float(rho))))
    centers,q=_table(center)
    ints=[(2*z*S+q)//(2*q) for z in centers]
    residual=[x*S-c*q for x,c in zip(centers,ints)]
    inv,unit=_table(x for row in inverse for x in row)
    A=[inv[m*i:m*(i+1)] for i in range(m)]
    # T=(W W')^{-1}, T_ij=(r/R)^|i-j| / (1-(r/R)^2), with common denominator.
    coeff=[r**i*R**(m+1-i) for i in range(m)]
    den=(R*R-r*r)*R**(m-1)
    T=[[coeff[abs(i-j)] for j in range(m)] for i in range(m)]
    diff=_dot(residual,[_dot(row,residual) for row in T])
    center_bound=_ceil_root(diff,q*q*den,2)
    G=_matmul(list(zip(*A)),_matmul(T,A))
    H=G
    for _ in range(1,power):H=_matmul(H,G)
    op=max(sum(abs(x) for x in row) for row in H)
    num,div=float(radius).as_integer_ratio()
    rad=_ceil_root(op*(num*S)**(2*power),(div*div*unit*unit*den)**power,2*power)
    return Shape(tuple(ints),center_bound+rad,r,B,P,variation)
