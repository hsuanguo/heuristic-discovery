"""Local arithmetic demonstrations. No files, network access, or hidden observations."""
from fractions import Fraction as F
import math
from prefix import PrefixGuard
from queries import Queries
from lattice import witness
from switches import single
from variation import correct
import numpy as np

def mismatch():
    b=[0,1,0]
    d=float(single([1]*3,b,1).min())
    paths=([0,2,2],[0,0,-2])
    assert all(2*x==p+q for x,p,q in zip(b,*paths))
    assert abs(d-1/math.sqrt(6))<1.e-12
    z=correct(np.ones((3,1)),np.array(b),variation=2.).step
    assert z.energy<1.e-16
    print(f'1. 三拍反例   最少 RMS {d:.6f}    保证改善上限 0')

def real():
    # A supplied physical set h in [-1, 1]; no statistical assumptions for this demo.
    p=PrefixGuard([0.],[[1.]],1.)
    b=[2.,-.5];z=[]
    for u,y in zip([1.,1.],b):
        z.append(p.step(u,y))
        assert p.gain_lower>=p.E-1.e-12
    lower,_=Queries([0.],[[1.]],1.).difference([[1.],[1.]],b,z)
    assert abs(2*lower-p.gain_lower)<1.e-10 and 1<=z[0]<1.001 and abs(z[1])<.001
    assert abs(p.gain_lower-2.25)<1.e-7 and abs(p.E-1.25)<.001
    print('2. 实时输出   ',[round(x,6) for x in z],f'   累计改善下界 {p.gain_lower:.6f}')
    print(f'              基线 RMS 下界 {p.error_lower():.6f}    允许总变化 {p.allowed_variation:.6f}（仅当前前缀）')

def grid():
    w=witness([[100],[101]],[1,0])
    z=w.edit(8)
    assert z.output==(F(155,256),F(100,256)) and z.energy==F(20201,65536)
    print(f'3. 精度限制   至少 RMS {w.rms_display():.6f}    严格改善需 {w.min_bits(strict_gain=True)} 位小数')
    print(f'              强保证需 {w.min_bits()} 位小数    8 位输出 {z.output}    保证至少省 {float(z.energy):.6f}')

if __name__=='__main__':
    mismatch();real();grid()
