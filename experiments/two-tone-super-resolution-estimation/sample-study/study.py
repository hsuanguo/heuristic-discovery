"""Preregistered blind comparison. Frequencies are scored only after prediction."""
from confirm import generate,beta,run as oldrun,csv,sys
from proposed import np,predict,ProcessPoolExecutor,os
import diskq
from collections import defaultdict

def plan():
    for N in (48,53,55,56,54,57,64,*range(49,53),*range(36,48)):
        yield '200',N,{48:300000,53:220000,54:1500000,55:550000,56:150000,57:80000,64:80000}.get(N,70000 if N>=50 else 20000)
    for case in ('100','150','175','250','300','500','1000','A','B','C','fixed','stress'):
        yield case,48,25000

def jobs():
    for i,(case,N,n) in enumerate(plan()):
        for j,start in enumerate(range(0,n,5000)):
            yield case,N,min(5000,n-start),2027230000+1000*i+j

def run(job):
    case,N,n,seed=job
    r=np.random.default_rng(seed)
    counts=np.zeros(14,dtype=np.int64)
    for j in range(0,n,512):
        y,f,d=generate(r,min(n-j,512),N,case)
        p,D=predict(y)
        est=diskq.refine(y,p,D)
        err=np.max(abs(np.stack([p[:,1],est],axis=1)-f[:,None,:]),axis=2)/d[:,None]
        old,new=(err<.50).T
        processed=(D[:,2]>=.14*(p[:,1,1]-p[:,1,0])*N)|(D[:,7]==0)
        counts+=np.array([old.sum(),new.sum(),(new&~old).sum(),(old&~new).sum(),
            *(err<.25).sum(0),*(err<.10).sum(0),*(err<.05).sum(0),
            (~np.isfinite(err)).any(1).sum(),processed.sum(),(est[:,0]>=est[:,1]).sum(),
            (np.max(abs(p[:,0]-f),axis=1)<d*.5).sum()])
    return job+tuple(counts)
def stats():
    allrows=defaultdict(lambda:np.zeros(15,dtype=np.int64))
    with open('blind.csv') as inp:
        reader=csv.reader(inp);next(reader)
        for job,row in zip(jobs(),reader,strict=True):
            k,N,n,seed,*nums=row
            assert job==(k,int(N),int(n),int(seed))
            allrows[k,int(N)]+=np.array([n]+nums,dtype=np.int64)
    panel=sum(1 for k,N in allrows if k=='200')
    print('case,N,n,prev_hits,new_hits,prev,new,delta,lower,upper,verdict,wins,losses,prev_quarter,new_quarter,prev_tenth,new_tenth,prev_twentieth,new_twentieth,invalid,refine,unordered,initial')
    for k,N in sorted(allrows):
        n,a,b,w,l,*other=allrows[k,N];assert b-a==w-l
        r=.05/(2*panel) if k=='200' else .025
        lo=beta.ppf(r,b,n-b+1) if b else 0.
        hi=beta.isf(r,b+1,n-b) if b<n else 1.
        status='aux' if k!='200' else 'pass' if lo>=.99 else 'below' if hi<.99 else 'open'
        print(k,N,n,a,b,a/n,b/n,(b-a)/n,lo,hi,status,w,l,*(x/n for x in other[:-4]),*other[-4:],sep=',')
if __name__=='__main__':
    if 'stats' in sys.argv:stats()
    else:
        print('case,N,n,seed,prev,new,wins,losses,prev_quarter,new_quarter,prev_tenth,new_tenth,prev_twentieth,new_twentieth,invalid,refine,unordered,initial',flush=True)
        with ProcessPoolExecutor(int(os.getenv('WORKERS',6))) as pool:
            for row in pool.map(run,jobs()):print(*row,sep=',',flush=True)
