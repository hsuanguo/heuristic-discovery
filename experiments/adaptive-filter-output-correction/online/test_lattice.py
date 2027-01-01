"""No data or estimated rates. Exact regression tests for the propositions in BOUNDARY.md."""
from fractions import Fraction as F
from itertools import product
from math import gcd,isqrt
from lattice import Packet,witness

def scalar():
    # All 1-column matrices and integer baselines in the small box.
    count=0
    for x,y in product(range(-2,3),repeat=2):
        if x==y==0:continue
        g=gcd(x,y);a=(y//g,-x//g)
        J=abs(y*x)//g;r=a[0]**2+a[1]**2
        for b in product(range(-2,3),repeat=2):
            for V in (0,F(1,2),2):
                w=witness([[x],[y]],b,V)
                G=abs(a[0]*b[0]+a[1]*b[1])-V*J
                assert w.j2==J*J and w.r==r
                for t in (0,F(1,2),1):
                    assert w.exceeds(t)==(G>0 and G**2>2*t*t*r)
                for k in (0,1,2,3,4):
                    z=w.edit(k)
                    assert z.steps==max(0,(G*(1<<k))//r)
                    assert z.energy==sum((p-q)**2 for p,q in zip(b,z.output))
                    # Test both endpoints of the exact interval, including a large unknown intercept.
                    for d in (-V,V):
                        f=[x*121,y*(121+d)]
                        gain=sum((s-t)**2-(v-t)**2 for s,v,t in zip(b,z.output,f))
                        assert gain>=z.energy
                for weak in (False,True):
                    p=next((p for p in range(12) if (G*(2<<p)>r if weak else G*(1<<p)>=r)),None)
                    assert p==w.min_bits(strict_gain=weak)
                count+=1
    return count
def full():
    # An independent 2-column cofactor calculation including column swaps and failures.
    checks=0
    for z in product((-1,0,1),repeat=6):
        x,y,t=z[:2],z[2:4],z[4:]
        det=lambda u,v:u[0]*v[1]-u[1]*v[0]
        a=(det(y,t),det(t,x),det(x,y))
        w=witness([x,y,t],[1,-2,1],'0.25')
        if not any(a):assert w is None
        else:
            A=tuple(i//gcd(*a) for i in a)
            assert w.direction in (A,tuple(-i for i in A))
        checks+=1
    for m in (1,2,3,5,13,32):
        X=[(1,)*i+(0,)*(m-i) for i in range(1,m+1)]+[(1,)*m]
        w=witness(X,[0]*m+[1])
        assert w.r==2 and w.q==1 and w.j2==m and w.min_bits()==1
        assert w.edit(1).energy==F(1,2)
        assert w.critical_variation_squared==F(1,m)
        if isqrt(m)**2==m:assert not witness(X,[0]*m+[1],F(1,isqrt(m))).exceeds()
    return checks
def packet():
    p=Packet(1,bits=8)
    assert not p.step(100,1)
    packet=p.step(101,0)
    w=witness([[100],[101]],[1,0])
    assert w.q==101 and w.j2==10100**2 and w.r==20201 and w.min_bits()==8
    assert w.min_bits(strict_gain=True)==7 and w.exceeds('0.5')
    assert packet==(F(155,256),F(100,256)) and p.energy==F(20201,65536)
    assert not p.step(1,0) and p.finish()==(0,)
    s=Packet(1,bits=1)
    assert s.step(1,0)==() and s.step(1,0)==(0,) and s.step(1,1)==(F(1,2),F(1,2))
    assert s.finish()==()
    # Zero start, nontrivial duration and switches, all rational. Check completed packets exactly.
    def play(u,b,h):
        q=Packet(3,F(1,2),18)
        data=[];fin=[]
        for i,(x,y) in enumerate(zip(u,b)):
            k=q.step(x,y);data.extend(k)
            assert i+1-len(data)<=q.m
            n=len(data)
            assert sum((b[j]-h[j])**2-(data[j]-h[j])**2 for j in range(n))>=q.energy
            fin.append(tuple(data))
        data.extend(q.finish())
        assert len(data)==len(u)
        return fin
    u=[1,2,-1,4,3,1,-2,-2,5,-3,4,5]
    b=[4,-3,2,1,0,7,-2,2,0,0,-2,7]
    f=[(2+F(i>=6,2))*v for i,v in enumerate(u)]
    h=play(u,b,f)
    for j in range(len(u)+1):
        assert play(u[:j],b[:j],f[:j])==h[:j]
    assert any(i!=j for i,j in zip(h[-1],b))
if __name__=='__main__':
    print('exact scalar identities',scalar())
    print('cofactor matrices',full())
    packet()
    print('exact latency, cutoff, prefix replay and completed-packet checks passed')
