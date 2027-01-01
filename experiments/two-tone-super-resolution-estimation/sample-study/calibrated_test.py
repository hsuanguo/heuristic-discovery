"""Supplementary test with explicitly known weak amplitude, outside blind track."""
from confirm import generate,beta,csv,sys,os,np,ProcessPoolExecutor
from calibrate import estimate
from collections import defaultdict
def plan():
    yield 48,1.,1000000
    for n in (46,47,49,50):yield n,1.,60000
    for gain in (.9,.95,.98,1.02,1.05,1.10):yield 48,gain,25000
def jobs():
    for i,(N,gain,n) in enumerate(plan()):
        for j,start in enumerate(range(0,n,5000)):
            yield N,gain,min(n-start,5000),2038300000+1000*i+j
def run(job):
    N,gain,n,seed=job
    r=np.random.default_rng(seed);ct=np.zeros(6,dtype=np.int64)
    for j in range(0,n,512):
        y,f,d=generate(r,min(512,n-j),N,'200')
        pred=estimate(y*gain)
        err=np.max(abs(pred-f),axis=1)/d
        ct+=np.array([*(int((err<t).sum()) for t in [.5,.25,.1,.05]),
                       (~np.isfinite(err)).sum(),(pred[:,0]>=pred[:,1]).sum()])
    return (*job,*ct)
def stats():
    counts=defaultdict(lambda:np.zeros(7,dtype=np.int64))
    with open('calibration.csv') as f:
        rows=csv.reader(f);next(rows)
        for row,job in zip(rows,jobs(),strict=True):
            assert tuple(row[:4])==tuple(map(str,job))
            counts[job[:2]]+=np.array([job[2],*row[4:]],dtype=np.int64)
    print('N,gain,n,hits,rate,lower,upper,quarter,tenth,twentieth,invalid,unordered')
    for (N,gain),values in counts.items():
        n,b,*aux,a,c=values
        print(N,gain,n,b,b/n,beta.ppf(.025,b,n-b+1),beta.isf(.025,b+1,n-b),*(k/n for k in aux),a,c,sep=',')
if __name__=='__main__':
    if 'stats' in sys.argv:stats()
    else:
        print('N,gain,n,seed,hits,quarter,tenth,twentieth,invalid,unordered',flush=True)
        with ProcessPoolExecutor(int(os.getenv('WORKERS',3))) as pool:
            for r in pool.map(run,jobs()):print(*r,sep=',',flush=True)
