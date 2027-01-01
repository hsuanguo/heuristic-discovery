"""Blind sequential acquisition. A batch row stops after 24 to 64 complex IQ samples."""
from study import *
checkpoints=(24,32,40,48,56,64)
def step(prefix):
    """Accept a single checkpoint batch. Return decisions and a per-record stop flag."""
    N=prefix.shape[1]
    if N not in checkpoints: raise ValueError('unsupported checkpoint')
    p,D=predict(prefix)
    if N==64:
        return diskq.refine(prefix,p,D),np.ones(len(p),dtype=bool)
    gap=np.maximum(np.diff(p[:,1],axis=1).ravel(),1e-14)
    g=N*gap
    close=np.max(abs(p[:,0]-p[:,1]),axis=1)<.3*gap
    done=(D[:,7]>=40)&close&(D[:,2]<.15*N/32*g)&(D[:,3]<.14*g*g)
    return p[:,1],done
def estimate(records):
    """Replay the acquisition policy on a set of 64-point records, using only prefixes."""
    if records.ndim!=2 or records.shape[1]<64:raise ValueError('expected >=64 columns')
    left=np.arange(len(records))
    output=np.empty((len(records),2));length=np.zeros(len(records),dtype=int)
    for N in checkpoints:
        if not len(left):break
        z,stop=step(records[left,:N])
        active=left[stop]
        length[active]=N;output[active]=z[stop]
        left=left[~stop]
    return output,length
def blocks():
    for j in range(50):
        yield '200',5000,2089000000+j
    for i,k in enumerate(['150','250','stress']):
        for j in range(4):
            yield k,5000,2089000100+i*10+j
def trial(job):
    case,n,seed=job
    r=np.random.default_rng(seed)
    cnt=np.zeros(9+len(checkpoints)*2,dtype=np.int64)
    for j in range(0,n,512):
        y,f,d=generate(r,min(512,n-j),64,case)
        pred,length=estimate(y)
        blind48=diskq.estimate(y[:,:48])
        assert np.isfinite(pred).all() and np.all(pred[:,0]<pred[:,1])
        assert np.isin(length,checkpoints).all()
        err=np.max(abs(pred-f),axis=1)/d
        ok=err<.5
        ref=np.max(abs(blind48-f),axis=1)/d<.5
        cnt+=np.array([length.sum(),ok.sum(),ref.sum(),(ok&~ref).sum(),(ref&~ok).sum(),(err<.25).sum(),(err<.1).sum(),(err<.05).sum(),(length<=48).sum(),
                     *[(length==q).sum() for q in checkpoints],*[((length==q)&~ok).sum() for q in checkpoints]])
    return job+tuple(cnt)
def summary():
    rows=defaultdict(lambda:np.zeros(22,dtype=np.int64))
    with open('adaptive.csv') as inp:
        reader=csv.reader(inp);next(reader)
        for job,row in zip(blocks(),reader,strict=True):
            assert list(map(str,job))==row[:3]
            rows[job[0]]+=np.array([row[1]]+row[3:],dtype=np.int64)
    print('case,n,meanN,upperN,rate,lower,rate48,wins,losses,quarter,tenth,twentieth,stop_by_48',*(f'n{q}' for q in checkpoints),*(f'miss{q}' for q in checkpoints),sep=',')
    for k,v in rows.items():
        n,sumN,b,a,w,l,s,t,u,z,*other=v
        assert w-l==b-a and sum(other[:6])==n and sum(other[6:])==n-b and sumN==np.dot(checkpoints,other[:6])
        upper=sumN/n+40*np.sqrt(np.log(40)/(2*n))
        lower=beta.ppf(.025,b,n-b+1)
        print(k,n,sumN/n,upper,b/n,lower,a/n,w,l,s/n,t/n,u/n,z/n,*other,sep=',')
if __name__=='__main__':
    if 'stats' in sys.argv:summary()
    else:
        print('case,n,seed,points,hits,fixed48,wins,losses,quarter,tenth,twentieth,by48',*(f'n{q}' for q in checkpoints),*(f'miss{q}' for q in checkpoints),sep=',',flush=True)
        with ProcessPoolExecutor(int(os.getenv('WORKERS',3))) as pool:
            for row in pool.map(trial,blocks()):print(*row,sep=',',flush=True)
