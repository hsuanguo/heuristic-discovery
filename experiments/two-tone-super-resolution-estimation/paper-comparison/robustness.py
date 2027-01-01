"""Supplementary holdout: vary amplitude ratio, keep scoring fixed."""
from experiment import *
from estimators import UNIT
def randomcase(theta,sigma,d,beta,seed,n=10000):
    r=np.random.default_rng(seed)
    mid=r.uniform(-np.pi/2+d/2,np.pi/2-d/2,n)
    side=r.choice([1,-1],size=n)
    ph=r.uniform(-np.pi,np.pi,n)
    v=np.exp(1j*((mid-side*d/2)[:,None]*t+theta*np.pi/180))+beta*np.exp(1j*(mid+side*d/2)[:,None]*t)
    y=v*np.exp(1j*ph[:,None])+sigma*np.sqrt(r.uniform(size=(n,10)))*np.exp(2j*np.pi*r.uniform(size=(n,10)))
    return y,mid[:,None]+np.array([-.5,.5])*d
def one(q):
    theta,sigma,d,beta,seed=q
    y,f=randomcase(*q)
    ue=unitary(y);ue5=unitary(y,m=5)
    a=np.concatenate([estimate(y[i:i+256]) for i in range(0,len(y),256)])
    est=dict(UE=ue,UE5=ue5,ML=a[:,0],SoftBox=a[:,1])
    hit={m:np.max(abs(p-f),axis=1)<d/2 for m,p in est.items()}
    h=hashlib.sha256(y.astype('<c16').tobytes()).hexdigest()
    return [q+[m,len(y),int((~v).sum()),v.mean(),int(v.all()),int((hit['SoftBox']&~v).sum()),int((~hit['SoftBox']&v).sum()),h] for m,v in hit.items()]
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool, open('out/holdout.csv','w',newline='') as f:
        writer=csv.writer(f);writer.writerow('angle sigma gap beta seed method n misses hit pass softbox_only baseline_only sha256'.split())
        tasks=[[th,.01,d,b,3719400+rep+th*10] for th,ds in [(0,[.6,.75,.9]),(72,[.20,.24,.28])] for d in ds for b in [1,3,10,100] for rep in [1,2]]
        for rows in pool.map(one,tasks):
            writer.writerows(rows);f.flush()
            print(rows[0][:5],[r[7] for r in rows],flush=True)
