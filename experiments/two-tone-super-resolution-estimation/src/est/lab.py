"""Single frozen comparison. Run only in this directory."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
from recheck import *
from estimators import unitary,op
import mixer, rule, analytic, prioralg as previous
import time,ctypes as ct,sys
lib=ct.CDLL(str(Path('multi.so').resolve()))
lib.multi.argtypes=[ct.c_int]*3+[ct.c_void_p]*3
lib.multi.restype=None
def grids(y,r=288):
    v=(y/np.linalg.norm(y,axis=1,keepdims=True))@op(r)
    x=np.ascontiguousarray(v.real);z=np.ascontiguousarray(v.imag)
    out=np.empty((len(y),8))
    lib.multi(len(y),r,x.shape[1],x.ctypes.data,z.ctypes.data,out.ctypes.data)
    return out[:,:2]
names=['UE','GridML','CML','Vote','BankB','BankC','Analytic','Adaptive','Aware','Target','Primary','Tradeoff','Original','EqualAB']
def estimates(y):
    _,b,c,_=rule.estimate(y,True)
    d,fall=analytic.estimate(y,True)
    h,_=previous.estimate(y,True)
    v=mixer.estimate(y)
    ml=np.concatenate([adaptive.profile(y[j:j+256],128)[0] for j in range(0,len(y),256)])
    m=np.concatenate([grids(y[j:j+256]) for j in range(0,len(y),256)])
    ans=np.stack([unitary(y),m,rule.loc(ml[:,1:3]),v,b,c,h[:,0],h[:,1],h[:,4],*d.transpose(1,0,2)],1)
    assert np.isfinite(ans[:,1:]).all()
    assert (np.diff(ans[:,1:],axis=2)>=0).all()
    return ans,fall
ranges=[(.075,1.65),(.03,.075),(.01,.03),(.01,1.65)]
labels=['A','B','D','direct']
counts=[21,23,12,8]
def seed(k,j):return 862350000+1000*k+j
def data(k,j):
    return mix(seed(k,j),5000,*ranges[k],115)[:2]
def digest(y):return hashlib.sha256(y.astype('<c16').tobytes()).hexdigest()
def run(job):
    k,j=job
    y,f=data(k,j)
    assert (np.diff(f)>0).all()
    pred,fall=estimates(y)
    loss=abs(pred-f[:,None,:]).max(2)/np.diff(f)
    return digest(y),loss,f,pred[:32],fall
def main():
    print(names,flush=True)
    Path('out').mkdir(exist_ok=True)
    t0=time.perf_counter()
    with ProcessPoolExecutor(int(os.getenv('WORKERS',7))) as pool:
        fut=[[pool.submit(run,(k,j)) for j in range(n)] for k,n in enumerate(counts)]
        for k,label in enumerate(labels):
            dig,err,truth,head,fall=zip(*(r.result() for r in fut[k]))
            e=np.concatenate(err)
            np.savez_compressed('out/'+label+'.npz',loss=e,f=np.concatenate(truth),audit=np.array(head),
                sha=dig,seed=[seed(k,j) for j in range(counts[k])],names=names,fall=np.concatenate(fall))
            print(label,len(e),np.round((e<(.25 if 4<=k<8 else .5)).mean(0)*100,3),sum(map(sum,fall)),round(time.perf_counter()-t0,1),flush=True)
if __name__=='__main__':main()
