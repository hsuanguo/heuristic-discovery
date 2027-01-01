"""Small-block audit, with the frozen estimator unchanged. Limit NumPy batch size."""
from study import *
import adaptive

def blocks(x,fun):
    return [fun(x[i:i+64]) for i in range(0,len(x),64)]
def fixed(x):
    return np.concatenate(blocks(x,diskq.estimate))
def step(x):
    ans,flags=zip(*blocks(x,adaptive.step))
    return np.concatenate(ans),np.concatenate(flags)
def sequential(records):
    assert records.shape[1]==64
    out=np.zeros((len(records),2))
    times=np.zeros(len(records),dtype=int)
    for n in adaptive.checkpoints:
        left=np.flatnonzero(times==0)
        if not len(left):break
        pred,done=step(records[left,:n])
        out[left[done]]=pred[done];times[left[done]]=n
    return out,times
def cases():
    for job in jobs():
        if job[0]=='200' and job[1] in (48,55): yield job
    for case,n,seed in adaptive.blocks():
        if case=='200':yield 'adaptive',64,n,seed
def replay(job):
    case,N,n,seed=job
    rng=np.random.default_rng(seed);cnt=pts=0
    for j in range(0,n,512):
        y,f,d=generate(rng,min(512,n-j),N,'200')
        if case=='adaptive':pred,t=sequential(y);pts+=t.sum()
        else:pred=fixed(y);pts+=len(y)*N
        cnt+=(abs(pred-f).max(1)<d*.5).sum()
    return (*job,cnt,pts)
def stats():
    ref={}
    for r in csv.DictReader(open('blind.csv')):
        ref[r['seed']]=[int(r['new']),int(r['n'])*int(r['N'])]
    for r in csv.DictReader(open('adaptive.csv')):
        ref[r['seed']]=[int(r['hits']),int(r['points'])]
    ct=defaultdict(lambda:np.zeros(7,dtype=np.int64))
    with open('small.csv') as fp:
        rr=csv.reader(fp);next(rr)
        for job,row in zip(cases(),rr,strict=True):
            assert row[:4]==list(map(str,job))
            b,t=map(int,row[4:]);n=int(row[2]);a,s=ref[row[3]]
            ct[job[1]]+=np.array([n,a,b,s,t,abs(a-b),abs(s-t)])
    print('N,n,old_hits,small_hits,old_mean,small_mean,sum_block_hit_diffs,sum_block_length_diffs')
    for k,(n,a,b,s,t,da,ds) in ct.items():print(k,n,a,b,s/n,t/n,da,ds,sep=',')
if __name__=='__main__':
    if 'stats' in sys.argv:stats()
    else:
        print('case,N,n,seed,hits,length',flush=True)
        with ProcessPoolExecutor(int(os.getenv('WORKERS',8))) as pool:
            for row in pool.map(replay,cases()):print(*row,sep=',',flush=True)
