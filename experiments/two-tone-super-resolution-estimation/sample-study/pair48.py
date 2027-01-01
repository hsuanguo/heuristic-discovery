"""Secondary diagnostic on the same raw data from the main 48-point comparison."""
import calibrate
from study import *
def run_pair(job):
    case,N,n,seed=job
    r=np.random.default_rng(seed);count=np.zeros(4,dtype=int)
    for j in range(0,n,512):
        y,f,d=generate(r,min(n-j,512),48,case)
        pred=calibrate.estimate(y)
        assert (pred[:,0]<pred[:,1]).all() and np.isfinite(pred).all()
        e=np.max(abs(pred-f),axis=1)/d
        count+=np.array([(e<v).sum() for v in (.5,.25,.1,.05)])
    return (*job,*count)
if __name__=='__main__':
    if 'stats' in sys.argv:
        a=np.zeros((3,4),dtype=int)
        with open('pair48.csv') as f,open('blind.csv') as g:
            rows=csv.reader(f);next(rows)
            other=csv.reader(g);next(other)
            for job,row in zip([z for z in jobs() if z[:2]==('200',48)],rows,strict=True):
                b=next(other)
                assert row[:4]==list(map(str,job))==b[:4]
                a[0]+=np.array([b[k] for k in (4,8,10,12)],dtype=int)
                a[1]+=np.array([b[k] for k in (5,9,11,13)],dtype=int)
                a[2]+=np.array(row[4:],dtype=int)
        print('kHz,n,previous,blind,calibrated')
        for t,vals in zip((100,50,20,10),a.T):print(t,300000,*(vals/300000),sep=',')
    else:
        print('case,N,n,seed,hits,quarter,tenth,twentieth',flush=True)
        with ProcessPoolExecutor(int(os.getenv('WORKERS',1))) as pool:
            for row in pool.map(run_pair,[z for z in jobs() if z[:2]==('200',48)]): print(*row,sep=',',flush=True)
