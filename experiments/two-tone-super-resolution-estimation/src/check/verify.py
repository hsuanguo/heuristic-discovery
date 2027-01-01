"""Independent input, CV integral and replay checks for the two bound runs."""
from bound import *
import summarize as summary
import fine_run
import math,subprocess

def control_check():
    import scipy.integrate as si
    # Integrate over true radius and max-of-ten normalized sample radii,
    # independently of the closed form implementation in summarize.py.
    def expect(x):
        if x<=.002:return 0.
        return si.quad(lambda v:min(1,(x/np.exp(v))**20),math.log(.002),math.log(.1),points=[math.log(x)] if x<.1 else [],epsabs=1e-11)[0]/math.log(50)
    for a,b in summary.spans:
        for s in [.5,1,2,4,8,16]:
            pts=[math.sqrt(x*s) for x in [.002,.1]]
            v=si.quad(lambda d: expect(d*d/s)/d,a,b,points=[t for t in pts if a<t<b],epsabs=1e-10)[0]/math.log(b/a)
            assert abs(v-summary.exact(a,b,s))<1e-9
    print('independent control integral check passed')

def batch_check(job):
    k,s,n,K=job
    y,tv=drawpair(s,n,k)
    lo,hi=summary.spans[k]
    ref,f,ratio,theta,sigma=mix(s,n,lo,hi,115)
    assert np.array_equal(y,ref)
    assert np.allclose(tv[:,0],f.mean(1)) and np.allclose(tv[:,1],np.diff(f).ravel()/2)
    x=tv[:,2]+1j*tv[:,3];b=tv[:,4]+1j*tv[:,5]
    a0=(x-b)/2;a1=(x+b)/2
    assert np.allclose(abs(a0)*abs(a1)*np.linalg.norm(y,axis=1)**2,ratio)
    yhat=a0[:,None]*np.exp(1j*f[:,0,None]*t)+a1[:,None]*np.exp(1j*f[:,1,None]*t)
    rad=abs(y/np.linalg.norm(y,axis=1,keepdims=True)-yhat).max(1)/np.minimum(abs(a0),abs(a1))
    assert np.all(rad<=sigma+1e-12)
    return True
if __name__=='__main__':
    summary.validate();control_check()
    fine_run.prepare()
    globalseeds=set()
    for jobs,file,routine in [(tasks(),'out/bound.npz',run),(fine_run.tasks2(),'fine/results.npz',fine_run.calc)]:
        x=np.load(file);records=x['records']
        assert np.array_equal(jobs,x['jobs'])
        for job in jobs:
            assert job[1] not in globalseeds
            globalseeds.add(job[1]);batch_check(job)
        select=[np.where(x['jobs'][:,0]==k)[0][0] for k in range(3)]
        for j in select:
            a=jobs[j]
            res=routine((a[0],a[1],a[2],a[3]))
            assert np.allclose(res[:,0],records[j,:,0],atol=1e-9) and np.allclose(res[:,4],records[j,:,4],atol=1e-9)
        print(file,len(jobs)*jobs[0][2],'input waveforms checked.', 3*jobs[0][2], 'scores re-evaluated')
