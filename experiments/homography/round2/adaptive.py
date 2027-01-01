"""Hierarchical model selection and robust probabilistic refinement."""
import numpy as np, cv2, poselib, pydegensac
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.special import logsumexp
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'lab'))
from candidate import graph_rank, w_dlt, residual, apply, normalize

NDOF={'identity':0,'translation':2,'similarity':4,'affine':6,'projective':8}

def mixture(H,a,b,area,scales=(.35,.7,1.4,2.8,5.6),smax=8.0):
    if H is None or not np.isfinite(H).all():return -np.inf,np.zeros(len(a)),1.
    e=np.minimum(residual(H,a,b),1e6);e2=e*e
    uniform=1/max(area,1.0)
    best=(-np.inf,np.zeros(len(a)),1.)
    for s0 in scales:
        s=s0;p=np.clip(np.mean(e<2.5*s),.02,.98)
        for j in range(5):
            log_i=np.log(p)-np.log(2*np.pi*s*s)-.5*e2/s**2
            log_o=np.log1p(-p)+np.log(uniform)
            logp=np.logaddexp(log_i,log_o)
            w=np.exp(log_i-logp)
            p=np.clip(w.mean(),.005,.995)
            s=np.clip(np.sqrt(np.sum(w*e2)/(2*max(w.sum(),1e-12))),.25,smax)
        log_i=np.log(p)-np.log(2*np.pi*s*s)-.5*e2/s**2
        log_o=np.log1p(-p)+np.log(uniform);lp=np.logaddexp(log_i,log_o)
        w=np.exp(log_i-lp)
        score=float(np.sum(lp-np.log(uniform)))
        if score>best[0]:best=(score,w,s)
    return best

def weighted_fit(a,b,w,kind):
    keep=w>1e-6
    if keep.sum()<max(4,NDOF[kind]//2):return None
    a=a[keep];b=b[keep];w=w[keep]
    if kind=='identity':return np.eye(3)
    if kind=='translation':
        t=np.average(b-a,axis=0,weights=w);return np.array([[1.,0,t[0]],[0,1.,t[1]],[0,0,1.]])
    if kind=='affine':
        X=np.c_[a,np.ones(len(a))];W=np.sqrt(w)
        H=np.linalg.lstsq(X*W[:,None],b*W[:,None],rcond=None)[0].T
        return np.vstack([H,[0,0,1.]])
    if kind=='similarity':
        x,y=a.T;u,v=b.T;o=np.ones(len(x));z=np.zeros(len(x))
        X=np.vstack([np.c_[x,-y,o,z],np.c_[y,x,z,o]])
        W=np.tile(np.sqrt(w),2)
        k=np.linalg.lstsq(X*W[:,None],np.r_[u,v]*W,rcond=None)[0]
        return np.array([[k[0],-k[1],k[2]],[k[1],k[0],k[3]],[0,0,1.]])
    return w_dlt(a,b,w)

def nonlinear(H,a,b,w,sym=False):
    ids=w>1e-4
    if ids.sum()<5:return H
    an,Ta=normalize(a[ids]);bn,Tb=normalize(b[ids])
    N=Tb@H@np.linalg.inv(Ta)
    if abs(N[2,2])<1e-9:return H
    p=(N/N[2,2]).ravel()[:8];sw=np.sqrt(w[ids])
    def fun(p):
        M=np.r_[p,1.].reshape(3,3)
        f=(apply(M,an)-bn)*sw[:,None]/Tb[0,0]
        if sym:
            try:bck=(apply(np.linalg.inv(M),bn)-an)*sw[:,None]/Ta[0,0]
            except np.linalg.LinAlgError:bck=np.ones_like(f)*1e6
            f=np.c_[f,bck]
        return np.nan_to_num(f.ravel(),nan=1e8,posinf=1e8,neginf=-1e8)
    fit=least_squares(fun,p,max_nfev=25)
    return np.linalg.solve(Tb,np.r_[fit.x,1.].reshape(3,3))@Ta

def balance_weights(a,b,power):
    if not power:return np.ones(len(a))
    k=min(12,len(a))
    def radius(p):
        r=cKDTree(p).query(p,k=k)[0][:,-1]
        return np.clip(r/max(np.median(r),1e-6),.25,4)
    return (radius(a)*radius(b))**(power/2)

def propose(a,b,q,seed,mode):
    n=len(a);orig=np.arange(n)
    if mode=='pose':
        plan=[(orig,'pose',4.,9000),(orig,'pose',12.,11000)]
    elif mode=='hybrid':
        r4,_=graph_rank(a,b,q,4)
        plan=[(orig,'pose',12.,8000),(orig,'pose',4.,4000),(orig,'degen',5.,4000),(r4,'prosac',6.,4000)]
    elif mode=='fast':
        plan=[(orig,'pose',12.,14000),(orig,'magsac',4.,6000)]
    else:raise ValueError(mode)
    for j,(order,method,t,it) in enumerate(plan):
        cv2.setRNGSeed(seed+j)
        aa=a[order];bb=b[order]
        try:
            if method=='pose':
                H,_=poselib.estimate_homography(aa,bb,{"max_iterations":it,"min_iterations":50,"success_prob":.999,"max_reproj_error":t,"seed":seed+j})
            elif method=='degen':
                H,_=pydegensac.findHomography(aa,bb,px_th=t,conf=.999,max_iters=it,seed=seed+j)
            else:
                flag=cv2.USAC_PROSAC if method=='prosac' else cv2.USAC_MAGSAC
                H,_=cv2.findHomography(aa,bb,flag,float(t),maxIters=it,confidence=.999)
            if H is not None and np.isfinite(H).all():yield H
        except Exception:continue

def estimate(a,b,q,seed,mode='pose',penalty=1.,balance=0.,nested=True,sym=False,smax=6.,return_meta=False):
    _,ix=np.unique(np.round(np.c_[a,b],5),axis=0,return_index=True);ix=np.sort(ix)
    a=a[ix];b=b[ix];q=q[ix]
    n=len(a)
    if n<4:return (None,'fail') if return_meta else None
    area=max(np.prod(np.maximum(np.ptp(b,axis=0),10)),100.)
    bw=balance_weights(a,b,balance)
    best=(-np.inf,None,'fail');starts=[]
    def assess(H,kind):
        ll,w,s=mixture(H,a,b,area,smax=smax)
        return (ll-.5*penalty*NDOF[kind]*np.log(n),w,s)
    for H in propose(a,b,q,seed,mode):
        score,w,s=assess(H,'projective')
        if score>best[0]:best=(score,H,'projective')
        starts.append((score,H,w))
    # Identity is a valid model, not a dataset label; evidence must support it.
    if nested:
        score,w,s=assess(np.eye(3),'identity')
        if score>best[0]:best=(score,np.eye(3),'identity')
        starts.append((score,np.eye(3),w))
    for _,H,w in sorted(starts,key=lambda x:x[0],reverse=True)[:2]:
        for kind in ('translation','similarity','affine','projective') if nested else ('projective',):
            try:
                cur=weighted_fit(a,b,w*bw,kind)
                if cur is None:continue
                for j in range(2):
                    score,ww,s=assess(cur,kind)
                    if score>best[0]:best=(score,cur,kind)
                    nxt=weighted_fit(a,b,ww*bw,kind)
                    if nxt is None:break
                    cur=nxt
                if kind=='projective':
                    cur=nonlinear(cur,a,b,ww*bw,sym=sym)
                score,ww,s=assess(cur,kind)
                if score>best[0]:best=(score,cur,kind)
            except (ValueError,np.linalg.LinAlgError,FloatingPointError):continue
    return (best[1],best[2]) if return_meta else best[1]
