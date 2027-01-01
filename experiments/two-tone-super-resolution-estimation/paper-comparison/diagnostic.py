"""Post hoc diagnostic. Only remove the q balance factor. Matched IQ."""
from robustness import *
import estimators as e
import ctypes as c
def one(args):
    b,seed=args; y,f=randomcase(72,.01,.28,b,seed)
    raw=e.grid;variant=c.CDLL(str(e.p/'ablate.so'))
    variant.run.argtypes=raw.run.argtypes;variant.run.restype=None
    rawsoft=None;row=[]
    for lib in [raw,variant]:
        e.grid=lib
        pred=np.vstack([estimate(y[i:i+256])[:,1] for i in range(0,len(y),256)])
        hit=np.max(abs(pred-f),axis=1)<.14
        row.append(int(hit.sum()))
        if rawsoft is None:rawsoft=hit
    e.grid=raw
    h=hashlib.sha256(y.astype('<c16').tobytes()).hexdigest()
    return [b,seed,len(y),*row,int(sum(~hit&rawsoft)),int(sum(hit&~rawsoft)),h]
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool,open('out/ablation.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('beta seed n soft_hits no_balance_hits soft_only no_balance_only sha256'.split())
        for row in pool.map(one,[(b,s) for b in [10,3,1,100] for s in [3720121,3720122]]):
            w.writerow(row);print(row[:7],flush=True);f.flush()
