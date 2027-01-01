"""Independent, paired comparisons. Start in this directory, build with make first."""
from proposed import predict, synth, ProcessPoolExecutor, np, os
from scipy.stats import beta
import sys,csv
from collections import defaultdict
def plan():
    for N in [64,*range(53,61),*range(34,53),61,62,63,72,80,90]:
        n=300000 if N==64 else 500000 if 54<=N<=58 else 120000 if 52<=N<=60 else 30000
        yield '200',N,n
    for case in ['100','150','175','250','300','500','1000','A','B','C']:
        yield case,64,50000
    for case in ['fixed','stress']:
        for N in [56,58,64,80,90,112,128,160]:
            yield case,N,30000
def jobs():
    for i,(case,N,n) in enumerate(plan()):
        for j,first in enumerate(range(0,n,10000)):
            yield case,N,min(n-first,10000),1287500000+i*1000+j
def generate(r,m,N,case):
    if case not in ('fixed','stress'):
        return synth(r,m,N,case)[:3]
    f=np.broadcast_to(np.array([.200,.202]),(m,2))
    E=np.exp(2j*np.pi*f[0,:,None]*np.arange(N))
    a=np.exp(2j*np.pi*r.random((m,2)))
    idx=r.integers(0,2,m)
    if case=='fixed':
        amp=np.exp(r.uniform(0,np.log(115),m))
        rad=np.exp(r.uniform(np.log(.002),np.log(.1),m))
    else:
        amp=np.full(m,100.)
        rad=np.full(m,.1)
    a[np.arange(m),idx]*=amp
    y=a@E
    y+=rad[:,None]*np.sqrt(r.random(y.shape))*np.exp(2j*np.pi*r.random(y.shape))
    return y,f,np.full(m,.002)
def run(job):
    case,N,n,seed=job
    r=np.random.default_rng(seed)
    counts=np.zeros(12,dtype=np.int64)
    for j in range(0,n,512):
        y,f,d=generate(r,min(n-j,512),N,case)
        pred,D=predict(y)
        err=np.max(abs(pred-f[:,None,:]),axis=2)/d[:,None]
        old,new=(err<.5).T
        counts+=np.array([old.sum(),new.sum(),(new&~old).sum(),(old&~new).sum(),
                    *(err<.25).sum(0),*(err<.10).sum(0),*(err<.05).sum(0),
                    (~np.isfinite(err)).any(1).sum(),(D[:,7]>0).sum()])
    return job+tuple(counts)
def stats():
    allrows=defaultdict(lambda:np.zeros(13,dtype=np.int64))
    with open('runs.csv') as inp:
        reader=csv.reader(inp);next(reader)
        for job,row in zip(jobs(),reader,strict=True):
            k,N,n,seed,*nums=row
            assert job==(k,int(N),int(n),int(seed))
            allrows[k,int(N)]+=np.array([n]+nums,dtype=np.int64)
    panel=sum(1 for k,N in allrows if k=='200')
    tail=.05/(2*panel)
    print('case,N,n,old_hits,new_hits,old_rate,new_rate,delta,lower,upper,verdict,wins,losses,old_quarter,new_quarter,old_tenth,new_tenth,old_twentieth,new_twentieth,invalid,used_grid')
    for k,N in sorted(allrows):
        n,a,b,w,l,*other=allrows[k,N];assert b-a==w-l
        r=tail if k=='200' else .025
        lo=beta.ppf(r,b,n-b+1) if b else 0.
        hi=beta.isf(r,b+1,n-b) if b<n else 1.
        status='aux' if k!='200' else 'pass' if lo>=.99 else 'below' if hi<.99 else 'open'
        print(k,N,n,a,b,a/n,b/n,(b-a)/n,lo,hi,status,w,l,*(x/n for x in other[:-2]),*other[-2:],sep=',')
if __name__=='__main__':
    if 'stats' in sys.argv:stats()
    else:
        print('case,N,n,seed,old,new,wins,losses,old_quarter,new_quarter,old_tenth,new_tenth,old_twentieth,new_twentieth,invalid,used_grid',flush=True)
        with ProcessPoolExecutor(int(os.getenv('WORKERS','7'))) as pool:
            for x in pool.map(run,jobs()):
                print(*x,sep=',',flush=True)
