import os,sys
os.environ.update(OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1",OMP_NUM_THREADS="1")
from recheck import *
from concurrent.futures import ProcessPoolExecutor
import ctypes as ct
import time
lib=ct.CDLL(str(Path('limits.so').resolve()))
lib.bound.argtypes=[ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p]
lib.bound.restype=None
def drawpair(seed,n,k):
    r=np.random.default_rng(seed)
    lo,hi=[(.075,1.65),(.03,.075),(.01,.03)][k]
    d=np.exp(r.uniform(np.log(lo),np.log(hi),n))
    beta=np.exp(r.uniform(0,np.log(115),n))
    theta=r.uniform(-np.pi,np.pi,n)
    sigma=np.exp(r.uniform(np.log(.002),np.log(.1),n))
    mid=r.uniform(-np.pi/2+d/2,np.pi/2-d/2,n)
    side=r.choice([1,-1],size=n)
    ph=r.uniform(-np.pi,np.pi,n)
    v=np.exp(1j*((mid-side*d/2)[:,None]*t+theta[:,None]))+beta[:,None]*np.exp(1j*(mid+side*d/2)[:,None]*t)
    y=v*np.exp(1j*ph[:,None])+sigma[:,None]*np.sqrt(r.uniform(size=(n,10)))*np.exp(2j*np.pi*r.uniform(size=(n,10)))
    norm=np.linalg.norm(y,axis=1)
    A=beta*np.exp(1j*ph)/norm;B=np.exp(1j*(ph+theta))/norm
    x=A+B;b=(A-B)*side
    a=np.column_stack((mid,d/2,x.real,x.imag,b.real,b.imag,r.uniform(size=n)))
    return y,a
def run(job):
    k,seed,n,K=job
    y,a=drawpair(seed,n,k)
    assert K>=2 and not K&(K-1)
    Y=np.ascontiguousarray(y/np.linalg.norm(y,axis=1,keepdims=True))
    z,_=adaptive.profile(y,160)
    out=np.zeros((len(y),8))
    lib.bound(n,Y.ctypes.data,z.ctypes.data,160,K,a.ctypes.data,out.ctypes.data)
    assert np.isfinite(out).all() and np.all((out[:,0]>=0)&(out[:,0]<=1))
    return out
def tasks():
    return [(k,691200000+100000*k+j,100,262144) for k,t in enumerate([273,81,46]) for j in range(t)]
def main():
    start=time.monotonic()
    jobs=tasks()
    assert len(set(x[1] for x in jobs))==len(jobs)
    with ProcessPoolExecutor(int(os.getenv('WORKERS',8))) as pool:
        data=[]
        for j,a in enumerate(pool.map(run,jobs)):
            data.append(a)
            if j%50==0:print(j,len(data),round(time.monotonic()-start,2),flush=True)
        np.savez_compressed('out/bound.npz',jobs=jobs,records=data)
    print('complete',len(jobs),time.monotonic()-start)
if __name__=='__main__':main()
