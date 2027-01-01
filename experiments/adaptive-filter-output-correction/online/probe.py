"""Development only. Privileged diagnostics use clean amplitudes, never passed to candidates."""
from study import *
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
n=4096;m=32;L=n-m+1
def load(seed,groups):
    data=subprocess.check_output(['node','bench.mjs',seed,str(groups)],cwd=HERE)
    a=np.frombuffer(data,dtype='<f8').reshape(groups,4*n+4)
    for stream in a:yield (*stream[:4*n].reshape(4,n),stream[-4:])
def norm(a):return np.linalg.norm(a)
def check(item):
    u,d,y,f,prior=item
    start=m-1
    e=(d-y)[start:]
    g=(f-y)[start:]
    X=sw(u,m)[:,::-1].copy()
    out={'truth':norm(g)/np.sqrt(L),'observed':norm(e)/np.sqrt(L),
          'earlyShare':(norm(g[:128])**2+norm(g[2048-start:2048-start+128])**2)/(g@g)}
    for j,b in enumerate((4096,1024,512,256)):out['C'+str(b)]=prior[j]
    for b in (4096,2048,1024,512,256,128):
        dots=[];gpart=0;yres=[];parts=[]
        for i in range(0,n,b):
            a=slice(max(0,i-start),i+b-start)
            x=X[a];h=g[a];p=y[start:][a]
            Q=np.linalg.qr(x,mode='reduced')[0]
            dots.append(x.T@h)
            gpart+=norm(Q.T@h)**2
            yres.append(norm(p-Q@(Q.T@p))**2)
            parts.append(norm(h)**2)
        out['coherent'+str(b)]=norm(np.sum(dots,axis=0))/sum(map(norm,dots))
        out['captured'+str(b)]=gpart/(g@g)
        out['trim'+str(b)]=np.sqrt(sum(sorted(yres)[:-1])/L)
        out['oracle'+str(b)]=np.sqrt(sum(yres)/L)
        if b!=4096:assert out['oracle'+str(b)]<out['truth']+1e-9
    return out
if __name__=='__main__':
    id=sys.argv[1]
    g=read(D/(id+'.plan.json'))['groups']
    rows=[check(r) for r in load(read(D/(id+'.seed.json'))['seed'],g)]
    a={k:float(np.mean([r[k] for r in rows])) for k in rows[0]}
    a.update({'pass'+k:float(np.mean([r[k]>.05 for r in rows])) for k in rows[0] if k.startswith(('C','trim','truth'))})
    output(id,{'metrics':a,'groups':g},rows)
