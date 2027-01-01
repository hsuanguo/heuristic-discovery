from experiment import *
from estimators import op,Q,UNIT
from robustness import randomcase
from soft import soft
def reference(y,r):
    # Independent least-squares residuals from projections on two
    # orthonormal real-frequency sum/difference columns.
    v=np.linspace(-np.pi/2,np.pi/2,2*(5*r//9)+1)
    i,j=np.triu_indices(len(v),k=1)
    a=np.exp(1j*t[:,None]*v)
    q=(a[:,i]+a[:,j]);w=a[:,i]-a[:,j]
    q/=np.linalg.norm(q,axis=0)
    w/=np.linalg.norm(w,axis=0)
    Y=y/np.linalg.norm(y,axis=1,keepdims=True)
    e=np.maximum(1-abs(Y@q.conj())**2-abs(Y@w.conj())**2,1e-14)
    u=Y@a.conj()/np.sqrt(10)
    rho=(a[:,i].conj()*a[:,j]).mean(axis=0).real
    g=1-rho**2
    p1=abs((u[:,i]-rho*u[:,j])/g)**2;p2=abs((u[:,j]-rho*u[:,i])/g)**2
    h=p1+p2+.5*e/g
    balance=np.maximum(1-((p1-p2)/h)**2,1e-15)
    mass=(e.min(1,keepdims=True)/e)**8/(g*h*h*balance*(1+(.24/balance)**8))
    pos=np.c_[v[i],v[j]]
    return pos[e.argmin(1)],mass@pos/mass.sum(1,keepdims=True)
def validate():
    for n in (4,5,6,10):
        np.testing.assert_allclose(Q(n).conj().T@Q(n),np.eye(n),atol=1e-13)
        np.testing.assert_allclose(Q(n)[::-1].conj(),Q(n),atol=1e-13)
    for m in [5,6]:
        rng=np.random.default_rng(31)
        freq=np.sort(rng.uniform(-1.57,1.57,(50,2)))
        freq=freq[np.diff(freq,axis=1).ravel()>.15]
        z=np.exp(1j*freq[:,:1]*t)+3*np.exp(1j*(freq[:,1:]*t+1.21))
        est=unitary(z,m)
        print('max UE noiseless absolute error',m,np.max(abs(est-freq)))
        np.testing.assert_allclose(est,freq,atol=1e-9,rtol=0)
    for a,s,d in [(0,10,600),(0,50,1050),(72,10,240),(72,2,100)]:
        y,*_=draw(a,s,d,N=12)
        r=estimate(y)
        l,w=reference(y,288)
        orig=estimate(y,192,True)[:,1]
        sref=np.array([(soft(x)+5)%10-5 for x in y])*UNIT
        print(a,s,d,'ML, SoftBox, Soft max abs diff vs independent reference',np.max(abs(r[:,0]-l)),np.max(abs(r[:,1]-w)),np.max(abs(orig-sref)))
        np.testing.assert_allclose(r[:,0],l,atol=1e-11,rtol=0)
        np.testing.assert_allclose(r[:,1],w,atol=1e-7,rtol=0)
        np.testing.assert_allclose(orig,sref,atol=1e-7,rtol=0)
    print('Passed')
def extreme():
    with open('out/extreme.csv','w',newline='') as f:
        wr=csv.writer(f);wr.writerow(['beta','R','n','UE','ML','SoftBox'])
        for b in [10,100]:
            y,target=randomcase(0,.01,.60,b,3719401)
            y=y[:1024];target=target[:1024]
            ue=unitary(y)
            for R in [288,576,1152,2304]:
                data=np.vstack([estimate(y[i:i+128],R) for i in range(0,len(y),128)])
                row=[b,R,len(y)]+[int((abs(x-target).max(1)<.30).sum()) for x in [ue,data[:,0],data[:,1]]]
                wr.writerow(row);print(row,flush=True)
if __name__=='__main__':validate();extreme()
