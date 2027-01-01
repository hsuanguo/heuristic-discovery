"""Swap origin into a different coset, then recompute gain and compare to original."""
from bound import *
from fine_run import prepare
import subprocess
def load(path):
    dll=ct.CDLL(str(Path(path).resolve()))
    dll.bound.argtypes=lib.bound.argtypes
    dll.bound.restype=None
    return dll
def switch():
    s=Path('fine/nested.cpp').read_text().replace('struct Grid{','static double *target;static double vmax;\nstruct Grid{')
    inst='value=marginal(y,ax,e,x,d,mm,cv);'
    assert s.count(inst)==1
    s=s.replace(inst,inst+"""
                    if(side==1&&value>vmax){
                        double r=((k-1+offset)*unit-(acc-e.proposal))/e.proposal;
                        if(r>0.01&&r<.99){
                            target[0]=e.c;target[1]=e.h;target[2]=x.real();target[3]=x.imag();
                            target[4]=d.real();target[5]=d.imag();target[6]=r;vmax=value;
                        }
                    }
""")
    s=s.replace('out+=8){','out+=7){target=out;vmax=0;').replace('copy(ans.begin(),ans.end(),out);','if(ans[5])out[1]=0.;')
    Path('fine/shift.cpp').write_text(s)
    subprocess.run('g++ -std=c++17 -O3 -march=native -fno-fast-math -shared -fPIC -I. fine/shift.cpp -o fine/shift.so'.split(),check=True)
    return load('fine/shift.so')
if __name__=='__main__':
    if not Path('fine/nested.so').exists():prepare()
    sh=switch();base=load('fine/nested.so')
    rows=[]
    for k in range(3):
        n=8;K=262144
        y,a=drawpair(929550000+k,n,k)
        Y=np.ascontiguousarray(y/np.linalg.norm(y,axis=1,keepdims=True))
        z,_=adaptive.profile(y,160)
        def call(L,u):
            O=np.zeros((n,7 if L is sh else 8))
            L.bound(n,Y.ctypes.data,z.ctypes.data,160,K,u.ctypes.data,O.ctypes.data)
            return O
        first=call(base,a);b=call(sh,a)
        jj=b[:,1]>0;b[~jj]=a[~jj]
        alt=call(base,b);old=call(lib,a)
        delta=abs(first[:,0]-alt[:,0])
        assert np.allclose(first[:,3],old[:,0],atol=1e-11,rtol=1e-10) and np.allclose(first[:,4],old[:,4],rtol=1e-10,atol=1e-11)
        print(k,jj.sum(),delta.max(),alt[:,5].sum(),flush=True)
        rows.extend(zip(np.full(n,k),jj.astype(int),first[:,0],alt[:,0],delta,alt[:,5]))
    with open('fine/shift_full.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('group switched gain alt_gain absolute_diff failures'.split());w.writerows(rows)
