"""Learning a ranking of geometry hypotheses from development scenes only."""
import numpy as np, cv2, pydegensac, json, time
import benchmark as b
from candidate import graph_rank,residual,refine,informative_score
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from pathlib import Path

def extract(H,a,c,q):
    e=residual(H,a,c)
    try: inv=residual(np.linalg.inv(H),c,a)
    except np.linalg.LinAlgError:inv=np.full(len(a),1e9)
    ratio=np.linalg.norm(np.ptp(c,axis=0))/max(np.linalg.norm(np.ptp(a,axis=0)),1e-8)
    out=[]
    for t in (2,4,8,16):
        w=np.maximum(1-(e/t)**2,0)
        s=w.sum()
        sym=np.maximum(1-(e**2+(inv*ratio)**2)/(2*t*t),0)
        out.extend([np.log1p(s),np.log1p(sym.sum()),np.log1p(s)/np.log1p(len(a))])
        if s>1:
            out.extend([np.average(q,weights=w),np.average(np.minimum(inv*ratio,50),weights=w)/10])
            for x in (a,c):
                z=x-np.average(x,axis=0,weights=w)
                cov=(z.T*w)@z/s
                d=np.linalg.det(cov)/max(np.linalg.det(np.cov(x.T)),1e-9)
                out.append(np.clip(d,1e-9,1)**.25)
        else:out.extend([1,5,0,0])
    return np.asarray(out)

def proposals(a,c,q,seed):
    _,ix=np.unique(np.round(np.c_[a,c],5),axis=0,return_index=True);ix=np.sort(ix)
    a=a[ix];c=c[ix];q=q[ix];n=len(a)
    r4,_=graph_rank(a,c,q,4);r8,_=graph_rank(a,c,q,8);r16,_=graph_rank(a,c,q,16)
    orig=np.arange(n)
    # 10 diverse hypothesis families, 2000 requested iterations each.
    configs=[(orig,cv2.USAC_MAGSAC,3),(orig,cv2.USAC_MAGSAC,8),(orig,cv2.USAC_DEFAULT,5),
             (r4,cv2.USAC_PROSAC,4),(r8,cv2.USAC_PROSAC,4),(r16,cv2.USAC_PROSAC,8),
             (r4[:max(12,n//5)],cv2.USAC_MAGSAC,4),(r8[:max(12,n//4)],cv2.USAC_MAGSAC,6),
             (orig,-1,3),(orig,-1,8)]
    for j,(order,method,t) in enumerate(configs):
        cv2.setRNGSeed(seed+j)
        try:
            if method==-1:H,_=pydegensac.findHomography(a[order],c[order],px_th=t,conf=.999,max_iters=2000,seed=seed+j)
            else:H,_=cv2.findHomography(a[order],c[order],method,float(t),maxIters=2000,confidence=.999)
        except Exception:continue
        if H is None or not np.isfinite(H).all():continue
        yield H,extract(H,a,c,q)
        try:
            H2=refine(H,a,c,float(t))
            if H2 is not None and np.isfinite(H2).all():yield H2,extract(H2,a,c,q)
        except (ValueError,np.linalg.LinAlgError,FloatingPointError):pass

def gather(split,repeats):
    groups=[]
    for scene,a,c,q,ga,gb in b.dataset(split):
        for i in range(repeats):
            seed=713+i*71
            start=time.perf_counter()
            hs=list(proposals(a,c,q,seed))
            ms=(time.perf_counter()-start)*1000
            if not hs: continue
            groups.append({"scene":scene,"seed":seed,"features":np.array([f for H,f in hs]),"errors":np.array([b.error(H,ga,gb) for H,f in hs]),"ms":ms})
    return groups

def fit(groups,alpha=10):
    pairs=[];targets=[];weights=[]
    for g in groups:
        F=g["features"];Y=np.log1p(g["errors"])
        ii,jj=np.triu_indices(len(F),1)
        X=F[ii]-F[jj];y=Y[ii]-Y[jj]
        if len(y):
            pairs.extend(X);targets.extend(y);weights.extend([1/len(y)]*len(y))
    X=np.array(pairs);y=np.array(targets);w=np.array(weights)
    # Linear pairwise ranking: learn strengths of metrics, not dataset/scene identity.
    std=np.maximum(np.std(X,axis=0),1e-6)
    model=Ridge(alpha=alpha,fit_intercept=False).fit(X/std,y,sample_weight=w)
    return model.coef_/std
def rows(groups,weights,loo=None):
    out=[]
    for g in groups:
        w=weights if loo is None else loo[g["scene"]]
        i=int(np.argmin(g["features"]@w))
        out.append({"scene":g["scene"],"seed":g["seed"],"rmse":float(g["errors"][i]),"ms":g["ms"]})
    return out

def choose(a,c,q,seed,weights):
    hs=list(proposals(a,c,q,seed))
    if not hs:return None
    return min(hs,key=lambda h:float(h[1]@weights))[0]

def main():
    out=Path('results')
    gs=gather('dev',3)
    alternatives={}
    for alpha in (.1,1,10,100):
        ws={s:fit([g for g in gs if g["scene"]!=s],alpha) for s in set(g["scene"] for g in gs)}
        rr=rows(gs,None,ws)
        alternatives[str(alpha)]={"summary":b.scenarios(rr),"rows":rr}
        print(alpha,alternatives[str(alpha)]["summary"],flush=True)
    opt=float(min(alternatives,key=lambda a:alternatives[a]["summary"]["mean_log1p"]))
    w=fit(gs,opt)
    (out/"learned_weights.json").write_text(json.dumps({"alpha":opt,"weights":w.tolist()},indent=2))
    (out/"learned_dev.json").write_text(json.dumps({"split":"leave-one-scene-out dev","results":alternatives,"selected_alpha":opt},indent=2))
if __name__=="__main__":main()
