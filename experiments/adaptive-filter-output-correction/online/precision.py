"""Finite-block arithmetic lemmas from PRECISION.md. Only the standard library.
All supplied bounds are assumptions in original count units, not estimates made by the routine.
"""
from fractions import Fraction as F
from operator import index
def _sq(x):return sum(t*t for t in x)
def _num(x):
    if isinstance(x,(float,bool)):raise ValueError('supply exact rational numbers')
    return F(x)
def _allowed(e2,g,b2):
    # B*epsilon + epsilon^2 <= g/4, including equality, no square roots.
    left=g/4-e2
    return left>=0 and left**2>=b2*e2
def sufficient_bits(n,guarantee,max_loss,edit_energy):
    """Smallest nonnegative p certified by the uniform rounding bound, not an exact minimum."""
    g,b2,E=map(_num,(guarantee,max_loss,edit_energy));n=index(n)
    if n<1 or min(g,b2,E)<0:raise ValueError('invalid block or bounds')
    if g==0 or E==0:return None
    p=0
    while True:
        e2=F(n,4<<(2*p))
        if e2<E/4 and _allowed(e2,g,b2):return p
        p+=1
def midpoint(b,z,guarantee,max_loss,p):
    """b integer baseline, z real (rational) proposal, g lower on gain, max_loss upper on L(z,f).
    Return the rounded midpoint when proved safe. Otherwise keep the full original block.
    No extra clipping or waveform rescaling is permitted after the check.
    """
    b=tuple(map(index,b));z=tuple(map(_num,z))
    g,B2=map(_num,(guarantee,max_loss));p=index(p)
    if not b or len(b)!=len(z) or min(g,B2,p)<0:raise ValueError('invalid bounds')
    S=1<<p
    mid=tuple((a+y)/2 for a,y in zip(b,z))
    out=tuple(F(round(t*S),S) for t in mid)
    e2=_sq(u-v for u,v in zip(mid,out))
    if not _allowed(e2,g,B2):return b,F(0)
    E=_sq(a-y for a,y in zip(b,out))
    return out,E
def demo():
    # Same b and X as the integer example, with extra information |h| <= 1/100.
    X=[100,101];b=[1,0];h0=F(100,20201)
    z=[x*h0 for x in X]
    E=_sq(u-w for u,w in zip(b,z))
    assert E==F(10201,20201)
    B2=20201*(h0+F(1,100))**2
    p=sufficient_bits(2,E,B2,E)
    out,energy=midpoint(b,z,E,B2,p)
    assert p==4 and out==(F(3,4),F(1,4)) and energy==F(1,8)
    for h in (F(-1,100),F(1,100)):
        L=lambda y:_sq(t-x*h for t,x in zip(y,X))
        assert L(b)-L(out)>=energy
    assert midpoint(b,z,E,B2,0)==((1,0),0)
    # The example is sensitive to the stated restriction, as it must be.
    h=F(-2)
    assert L(b)-L(out)<0
    for scale in (0,1,2,3,4):
        y=[F(a)+F(scale,4)*(t-a) for a,t in zip(b,z)]
        mid=[(a+t)/2 for a,t in zip(b,y)]
        assert L(b)-L(mid)-_sq(a-t for a,t in zip(b,mid))==(L(b)-L(y))/2
    print('bounded example: sufficient fractional bits',p,'output',out,'certified saving',energy)
if __name__=='__main__':demo()
