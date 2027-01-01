"""Accounting only. Measures repeated replay of fixed inputs and asserts the existing values."""
from study import *
from arena import cal,seedseq
from radius_dev import ar
from closed import tube2
from switches import single,xy
from variation import correct
from frontier import profile
import platform,numpy as np,statistics
def stats(x):
    return dict(n=len(x),median=statistics.median(x),p90=float(np.quantile(x,.9)),raw=x)
def measure(fn,n=11):
    val=fn()
    a=[]
    for i in range(n):
        s=time.perf_counter_ns();val=fn()
        a.append((time.perf_counter_ns()-s)*1.e-6)
    return stats(a),val
def audit():
    p=read(D/'prefix-final.seed.json')['seed'];d=read(D/'dynamic.seed.json')['seed']
    row,obj,u,v,y=cal(p,0)
    with gzip.open(D/'prefix-final.jsonl.gz') as stream:expect=json.loads(next(stream))['full']['ordinary']
    node=json.loads(subprocess.check_output(['node','timing.mjs'],input=json.dumps(row).encode()))
    assert abs(node['anchor']-expect['bound'])<1.e-12
    ctime,r=measure(lambda:tube2(u,y,32,.05))
    assert r.radius==obj.radius
    z=subprocess.check_output(['node','track.mjs'],input=json.dumps([d,0,1]).encode())
    history=np.frombuffer(z,dtype='<f8')[:32*4096].reshape(4,-1)
    u,_,b,_=history[:,-4096:]
    with gzip.open(D/'dynamic.jsonl.gz') as stream:expected=json.loads(next(stream))['motion']
    X,a=xy(u,b,32)
    st,bnd=measure(lambda:single(u,b,32).min())
    vt,r=measure(lambda:correct(X,a,2.,64,tolerance=.00005))
    kt,f=measure(lambda:profile(u,b,32,4,128,4))
    for t,v in ((bnd,'one'),(r.step.rms_lower,'tv'),(f.lower[4],'k4')):assert abs(t-expected[v])<1.e-10
    cpu=platform.processor()
    if sys.platform=='win32':
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
            cpu=winreg.QueryValueEx(key,'ProcessorNameString')[0]
    return dict(cpu=cpu,os=platform.platform(),python=platform.python_version(),node=node['node'],numpy=np.__version__,
      instance_bytes=node['bytes'],prefix_us=stats(node['times']),calibration_ms=ctime,tv_ms=vt,one_ms=st,k4_ms=kt,
      note='Group 0 each. Existing locked results only, single-thread BLAS. Full repeated Python calls, one warmup. JS step loop only, ten warmups.')
if __name__=='__main__':
    a=audit()
    if '--save' in sys.argv:save(D/'timing.json',a)
    print({k:(round(v['median'],4),round(v['p90'],4)) if isinstance(v,dict) else v for k,v in a.items()})
