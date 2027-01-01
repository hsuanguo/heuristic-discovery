"""Relabel a nonzero-mass alternative as the true latent state, preserving the orbit."""
from bound import *
from summarize import *
import subprocess
def build():
    p=Path('limits.cpp').read_text()
    a=p.index('struct Grid{');p=p[:a]+'static double *swap_out;\n'+p[a:]
    q='value=marginal(y,ax,e,x,d,mm,cv);'
    assert p.count(q)==1
    p=p.replace(q,q+'''
                    if(value>0 && !swap_out[1]){
                        swap_out[0]=e.c;swap_out[1]=e.h;
                        swap_out[2]=x.real();swap_out[3]=x.imag();
                        swap_out[4]=d.real();swap_out[5]=d.imag();
                        swap_out[6]=((k-1+offset)*unit-(acc-e.proposal))/e.proposal;
                    }
''')
    p=p.replace('out+=8){','out+=7){swap_out=out;').replace('copy(ans.begin(),ans.end(),out);','if(ans[5]!=0.)swap_out[1]=0.;')
    Path('swap.cpp').write_text(p)
    subprocess.run(['g++','-std=c++17','-fPIC','-shared','-O3','-march=native','-fno-fast-math','swap.cpp','-o','swap.so'],check=True)
    dll=ct.CDLL(str(Path('swap.so').resolve()))
    dll.bound.argtypes=lib.bound.argtypes
    dll.bound.restype=None
    return dll
def check():
    validate();dll=build()
    results=[]
    for k in range(3):
        n=100;K=16384
        y,a=drawpair(531400000+k,n,k)
        Y=np.ascontiguousarray(y/np.linalg.norm(y,axis=1,keepdims=True))
        z,_=adaptive.profile(y,160)
        def call(L,u):
            O=np.zeros((n,8 if L is lib else 7))
            L.bound(n,Y.ctypes.data,z.ctypes.data,160,K,u.ctypes.data,O.ctypes.data)
            return O
        nom=call(lib,a);other=call(dll,a)
        mask=(other[:,1]>0)&(other[:,6]>0)&(other[:,6]<1)
        other[~mask]=a[~mask]; alt=call(lib,other)
        err=abs((nom[:,0]-nom[:,4])-(alt[:,0]-alt[:,4]))
        print('orbit',k,mask.sum(),np.quantile(err,[.5,.95,1.]),flush=True)
        results.extend(zip(np.full(n,k),mask.astype(int),nom[:,0],alt[:,0],nom[:,4],alt[:,4],err))
    with open('out/relabel.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['stratum','swapped','score','alt_score','control','alt_control','absolute_difference']);w.writerows(results)
if __name__=='__main__':check()
