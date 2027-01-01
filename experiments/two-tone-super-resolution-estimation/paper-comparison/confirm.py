"""New seeds, separate from diagnosis. Keep ALL cases and errors."""
from diagnostic import *
def study(args):
    th,d,b,seed=args; y,f=randomcase(th,.01,d,b,seed)
    raw=e.grid;variant=c.CDLL(str(e.p/'ablate.so'))
    variant.run.argtypes=raw.run.argtypes;variant.run.restype=None
    preds={'UE':unitary(y),'UE5':unitary(y,m=5)}
    for lib in [raw,variant]:
        e.grid=lib
        pred=np.vstack([estimate(y[i:i+256]) for i in range(0,len(y),256)])
        if lib is raw:preds.update(ML=pred[:,0],SoftBox=pred[:,1])
        else:
            assert np.allclose(pred[:,0],preds['ML'],atol=1.e-8)
            preds['NoBalance']=pred[:,1]
    e.grid=raw
    h=hashlib.sha256(y.astype('<c16').tobytes()).hexdigest()
    hit={k:abs(v-f).max(1)<d/2 for k,v in preds.items()}
    np.savez_compressed('out/confirm_%s_%s_%s.npz'%(th,b,seed),**preds,truth=f)
    return [args+[k,len(y),int(v.sum()),int((~v).sum()),int((hit['NoBalance']&~v).sum()),int((~hit['NoBalance']&v).sum()),h] for k,v in hit.items()]
if __name__=='__main__':
    jobs=[[th,d,b,80799400+a+th*10] for th,d in [(72,.28),(0,.60)] for b in [3,10,100] for a in [0,1,2]]
    with ProcessPoolExecutor(3) as pool,open('out/confirm.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('angle gap beta seed method n hits misses new_only control_only sha256'.split())
        for rows in pool.map(study,jobs):
            w.writerows(rows);print(rows[0][:4],[r[7] for r in rows],flush=True);f.flush()
