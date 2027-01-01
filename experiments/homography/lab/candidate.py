"""Geometry-aware consensus with a fixed proposal budget and robust local refinement.

The only observations are tentative point pairs and optional descriptor ratios.
No labels, scene ids or true geometry enter this module.
"""
import cv2, numpy as np
from scipy.spatial.distance import cdist
from scipy.optimize import least_squares

def apply(H,p):
    z=p@H[:,:2].T+H[:,2]
    with np.errstate(divide="ignore",invalid="ignore"):
        return z[:,:2]/z[:,2,None]

def normalize(p):
    c=np.mean(p,axis=0);s=np.sqrt(2)/max(np.mean(np.linalg.norm(p-c,axis=1)),1e-10)
    T=np.array([[s,0,-s*c[0]],[0,s,-s*c[1]],[0,0,1.]])
    return (p-c)*s,T

def w_dlt(a,b,w):
    keep=w>1e-7
    if keep.sum()<4:return None
    an,Ta=normalize(a[keep]);bn,Tb=normalize(b[keep]);w=np.sqrt(w[keep]);n=len(an)
    x,y=an.T;u,v=bn.T;o=np.ones(n);z=np.zeros(n)
    A=np.vstack((np.c_[x,y,o,z,z,z,-u*x,-u*y,-u]*w[:,None],
                 np.c_[z,z,z,x,y,o,-v*x,-v*y,-v]*w[:,None]))
    _,_,V=np.linalg.svd(A,full_matrices=n==4)
    H=np.linalg.solve(Tb,V[-1].reshape(3,3))@Ta
    return H/max(np.linalg.norm(H),1e-20)

def residual(H,a,b):
    p=apply(H,a);e=np.linalg.norm(p-b,axis=1)
    return np.nan_to_num(e,nan=1e9,posinf=1e9,neginf=1e9)

def graph_rank(a,b,q,k=16):
    n=len(a)
    if n<5:return np.arange(n),np.ones(n)
    k=min(k,n-1)
    # Joint local proximity: normalized distance by neighborhood radius in each image.
    D=cdist(a,a);E=cdist(b,b);np.fill_diagonal(D,np.inf);np.fill_diagonal(E,np.inf)
    da=np.maximum(np.partition(D,k-1,axis=1)[:,k-1],1e-5)
    db=np.maximum(np.partition(E,k-1,axis=1)[:,k-1],1e-5)
    D=D/np.sqrt(da[:,None]*da[None,:]);E=E/np.sqrt(db[:,None]*db[None,:])
    C=np.exp(-2*np.maximum(D,E)**2)
    # Descriptor prior used only when the supplied ratios carry information.
    if np.ptp(q)>1e-10:
        order=np.argsort(q,kind="stable");r=np.empty(n);r[order]=np.linspace(0,1,n);prior=np.exp(-2.5*r)
    else:prior=np.ones(n)
    strength=C@prior
    # Neighbor coherence encourages consistent local groups of matches.
    second=C@(prior*(strength+0.2))
    score=prior**.6*(strength+.1)**.7*(second+.1)**.3
    return np.argsort(-score,kind="stable"),score

def quality(H,a,b,scale):
    if H is None or not np.isfinite(H).all():return -np.inf
    e=residual(H,a,b)
    # Soft support; unlike hard threshold, gives a preference to lower residuals.
    s=np.maximum(1-(e/scale)**2,0)
    # Penalize near-coincident duplicate support by unique correspondence filtering upstream.
    return float(np.sum(s))

def refine(H,a,b,scale):
    if H is None:return None
    e=residual(H,a,b)
    for _ in range(5):
        w=np.maximum(1-(e/scale)**2,0)**2
        h=w_dlt(a,b,w)
        if h is None:break
        if quality(h,a,b,scale)<quality(H,a,b,scale)*.98:break
        H=h;e=residual(H,a,b)
    # Fit forward pixel residuals in normalized coordinates for numerical stability.
    keep=e<scale
    if keep.sum()>=5:
        aa=a[keep];bb=b[keep]
        an,Ta=normalize(aa);bn,Tb=normalize(bb)
        N=Tb@H@np.linalg.inv(Ta)
        if abs(N[2,2])>1e-8:
            p=(N/N[2,2]).ravel()[:8]
            def fun(p):
                model=np.r_[p,1.].reshape(3,3)
                rr=(apply(model,an)-bn).ravel()/Tb[0,0]
                return np.nan_to_num(rr,nan=1e8,posinf=1e8,neginf=-1e8)
            fit=least_squares(fun,p,loss="soft_l1",f_scale=max(.7,scale/3),max_nfev=35)
            hh=np.linalg.solve(Tb,np.r_[fit.x,1.].reshape(3,3))@Ta
            if quality(hh,a,b,scale)>=quality(H,a,b,scale)*.98:H=hh
    return H

def estimate(a,b,q,seed,scale=4.,k=16,variant="graph",refinement=True):
    # Drop exact duplicate tentative pairs (do not count repeated copies as independent evidence).
    _,ix=np.unique(np.round(np.c_[a,b],5),axis=0,return_index=True)
    ix=np.sort(ix);a=a[ix];b=b[ix];q=q[ix]
    if len(a)<4:return None
    ranking,_=graph_rank(a,b,q,k)
    n=len(a);identity=np.arange(n)
    if variant=="graph":
        props=[(ranking,cv2.USAC_PROSAC,scale,7000),(identity,cv2.USAC_PROSAC,scale,5000),
               (identity,cv2.USAC_MAGSAC,scale,5000),(ranking,cv2.USAC_PROSAC,max(1.5,scale*.5),3000)]
    elif variant=="graph-only":
        props=[(ranking,cv2.USAC_PROSAC,scale,12000),(ranking,cv2.USAC_PROSAC,max(1.5,scale*.5),8000)]
    elif variant=="no-graph":
        props=[(identity,cv2.USAC_PROSAC,scale,10000),(identity,cv2.USAC_MAGSAC,scale,10000)]
    else:raise ValueError("unknown variant")
    best=None;score=-np.inf
    for j,(order,mode,t,budget) in enumerate(props):
        cv2.setRNGSeed(seed+j)
        try:H,_=cv2.findHomography(a[order],b[order],mode,float(t),maxIters=budget,confidence=.999)
        except cv2.error:continue
        if H is None:continue
        if refinement:
            try: H=refine(H,a,b,scale)
            except (ValueError,np.linalg.LinAlgError,FloatingPointError):pass
        s=quality(H,a,b,scale)
        if s>score:best=H;score=s
    return best

# Second structural branch: prefer geometrically informative support to dense but
# spatially degenerate support. This helps when repeated motifs produce a larger
# false match cluster than the actual plane.
_estimate_r1 = estimate

def informative_score(H,a,b,q,scale,power):
    if H is None or not np.isfinite(H).all():return -np.inf
    e=residual(H,a,b)
    w=np.maximum(1-(e/scale)**2,0)
    if np.count_nonzero(w)>3:
        def spread(x):
            mean=np.average(x,axis=0,weights=w)
            d=x-mean
            cov=(d.T*w)@d/w.sum()
            all_cov=np.cov(x.T)
            return min(1.0,max(1e-9,np.linalg.det(cov)/max(np.linalg.det(all_cov),1e-9)))**.25
        cover=np.sqrt(spread(a)*spread(b))
        return float(w.sum()*(max(cover,.05)**power))
    return -np.inf

def estimate(a,b,q,seed,scale=5.,k=16,variant="graph",refinement=True,power=.5):
    if variant!="coverage":return _estimate_r1(a,b,q,seed,scale,k,variant,refinement)
    _,ix=np.unique(np.round(np.c_[a,b],5),axis=0,return_index=True);ix=np.sort(ix)
    a=a[ix];b=b[ix];q=q[ix]
    if len(a)<4:return None
    r4,_=graph_rank(a,b,q,4);r8,_=graph_rank(a,b,q,8);r16,_=graph_rank(a,b,q,16)
    identity=np.arange(len(a))
    # Five distinct samplers, equal total requested iteration cap.
    props=[(r4,cv2.USAC_PROSAC,scale,4000),(r8,cv2.USAC_PROSAC,scale,4000),
           (r16,cv2.USAC_PROSAC,scale,4000),(identity,cv2.USAC_MAGSAC,scale,4000),
           (r4,cv2.USAC_PROSAC,max(1.5,scale*.5),4000)]
    best=None;score=-np.inf
    for j,(order,mode,t,budget) in enumerate(props):
        cv2.setRNGSeed(seed+j)
        try: H,_=cv2.findHomography(a[order],b[order],mode,float(t),maxIters=budget,confidence=.999)
        except cv2.error:continue
        if H is None:continue
        s=informative_score(H,a,b,q,scale,power)
        if s>score:best=H;score=s
    if best is not None and refinement:
        try:
            # Score and refinement are separate: avoid moving to a degenerate cluster.
            hh=refine(best,a,b,scale)
            if informative_score(hh,a,b,q,scale,power)>=score*.97:best=hh
        except (ValueError,np.linalg.LinAlgError,FloatingPointError):pass
    return best

_estimate_r2 = estimate

def estimate(a,b,q,seed,scale=5.,k=16,variant="graph",refinement=True,power=.5):
    if variant!="subset":return _estimate_r2(a,b,q,seed,scale,k,variant,refinement,power)
    _,ix=np.unique(np.round(np.c_[a,b],5),axis=0,return_index=True);ix=np.sort(ix)
    a=a[ix];b=b[ix];q=q[ix]
    n=len(a)
    if n<4:return None
    r4,_=graph_rank(a,b,q,4);r8,_=graph_rank(a,b,q,8);r16,_=graph_rank(a,b,q,16)
    original=np.arange(n)
    def subset(r,frac):return r[:min(n,max(12,int(frac*n)))]
    props=[(subset(r4,.10),cv2.USAC_MAGSAC,scale,2500),
           (subset(r4,.25),cv2.USAC_MAGSAC,scale,2500),
           (subset(r8,.2),cv2.USAC_MAGSAC,scale,2500),
           (subset(r16,.25),cv2.USAC_MAGSAC,scale,2500),
           (subset(original,.25),cv2.USAC_MAGSAC,scale,2500),
           (r4,cv2.USAC_PROSAC,scale,2500),
           (r8,cv2.USAC_PROSAC,scale,2500),
           (original,cv2.USAC_MAGSAC,scale,2500)]
    best=None;score=-np.inf
    for j,(order,mode,t,budget) in enumerate(props):
        cv2.setRNGSeed(seed+j)
        try:H,_=cv2.findHomography(a[order],b[order],mode,float(t),maxIters=budget,confidence=.999)
        except cv2.error:continue
        if H is None:continue
        s=informative_score(H,a,b,q,scale,power)
        if s>score:best=H;score=s
    if best is not None and refinement:
        try:
            hh=refine(best,a,b,scale)
            if informative_score(hh,a,b,q,scale,power)>=score*.97:best=hh
        except (ValueError,np.linalg.LinAlgError,FloatingPointError):pass
    return best

_estimate_r3 = estimate

def custom_proposals(a,b,q,seed,scale,power,budget=15000):
    n=len(a);rng=np.random.default_rng(seed)
    an,Ta=normalize(a);bn,Tb=normalize(b);iTb=np.linalg.inv(Tb)
    r4,g4=graph_rank(a,b,q,4);r8,g8=graph_rank(a,b,q,8);r16,g16=graph_rank(a,b,q,16)
    # Each subset strategy has equal access to the same tentative correspondences.
    # Draw without replacement using random-key ranking. Progressive subset sizes
    # encourage early high-confidence hypotheses and later diverse, wider support.
    pools=[r4,r8,r16,np.arange(n)]
    finalists=[]
    # Covariance moments in normalized coordinates; support spread is independent of scale.
    Ax=np.c_[an,an[:,0]**2,an[:,1]**2,an[:,0]*an[:,1]]
    Bx=np.c_[bn,bn[:,0]**2,bn[:,1]**2,bn[:,0]*bn[:,1]]
    detA=max(np.linalg.det(np.cov(an.T)),1e-9)
    detB=max(np.linalg.det(np.cov(bn.T)),1e-9)
    for k0 in range(0,budget,192):
        m=min(192,budget-k0)
        choices=np.empty((m,4),int)
        for group in range(4):
            ids=np.where((np.arange(m)+k0)%4==group)[0]
            if len(ids)==0:continue
            # Log-uniform prefix sizes; no test-dependent threshold.
            sizes=np.clip((12*(max(1,n/12)**rng.random(len(ids)))).astype(int),4,n)
            vals=rng.random((len(ids),n))
            vals[np.arange(n)[None,:]>=sizes[:,None]]=2.
            idx=np.argpartition(vals,3,axis=1)[:,:4]
            choices[ids]=pools[group][idx]
        u=an[choices];v=bn[choices]
        x,y=u[:,:,0],u[:,:,1];xx,yy=v[:,:,0],v[:,:,1]
        z=np.zeros_like(x);o=np.ones_like(x)
        lhs=np.concatenate([np.stack([x,y,o,z,z,z,-xx*x,-xx*y],-1),
                            np.stack([z,z,z,x,y,o,-yy*x,-yy*y],-1)],axis=1)
        rhs=np.concatenate([xx,yy],axis=1)
        det=np.linalg.det(lhs);ok=np.abs(det)>1e-9
        if not ok.any():continue
        hs=np.linalg.solve(lhs[ok],rhs[ok,:,None]).squeeze(-1)
        H=np.concatenate([hs,np.ones((len(hs),1))],axis=1).reshape(-1,3,3)
        H=iTb@H@Ta
        p=np.einsum('bij,nj->bni',H[:,:,:2],a)+H[:,:,2][:,None,:]
        with np.errstate(divide='ignore',invalid='ignore',over='ignore'):
            e2=np.sum((p[:,:,:2]/p[:,:,2,None]-b[None])**2,axis=2)
        w=np.nan_to_num(np.maximum(1-e2/scale**2,0),nan=0,posinf=0,neginf=0)
        sw=w.sum(axis=1);den=np.maximum(sw,1e-10)
        def spread(X,all_det):
            mom=w@X/den[:,None];det=(mom[:,2]-mom[:,0]**2)*(mom[:,3]-mom[:,1]**2)-(mom[:,4]-mom[:,0]*mom[:,1])**2
            return np.clip(det/all_det,1e-9,1)**.25
        cover=np.sqrt(spread(Ax,detA)*spread(Bx,detB))
        s=sw*np.maximum(cover,.05)**power
        # Retain a diverse set in score rank (near-identical hypotheses may repeat).
        for ix in np.argsort(s)[-3:]:
            if sw[ix]>3:finalists.append((float(s[ix]),H[ix]))
        finalists=sorted(finalists,key=lambda z:z[0],reverse=True)[:18]
    return [h for s,h in finalists[:8]]

def estimate(a,b,q,seed,scale=5.,k=16,variant="graph",refinement=True,power=.5):
    if variant!="direct":return _estimate_r3(a,b,q,seed,scale,k,variant,refinement,power)
    _,ix=np.unique(np.round(np.c_[a,b],5),axis=0,return_index=True);ix=np.sort(ix)
    a=a[ix];b=b[ix];q=q[ix]
    if len(a)<4:return None
    Hs=custom_proposals(a,b,q,seed,scale,power,15000)
    cv2.setRNGSeed(seed)
    try:
        H,_=cv2.findHomography(a,b,cv2.USAC_MAGSAC,float(scale),maxIters=5000,confidence=.999)
        if H is not None:Hs.append(H)
    except cv2.error:pass
    best=None;score=-np.inf
    for H in Hs:
        for step in range(2):
            s=informative_score(H,a,b,q,scale,power)
            if s>score:best=H;score=s
            if step==0 and refinement:
                try:H=refine(H,a,b,scale)
                except (ValueError,np.linalg.LinAlgError,FloatingPointError):break
    return best

_estimate_r4 = estimate

def combined_score(H,a,b,q,scale,power):
    if H is None or not np.isfinite(H).all():return -np.inf
    try:
        ea=residual(np.linalg.inv(H),b,a);eb=residual(H,a,b)
    except np.linalg.LinAlgError:return -np.inf
    # Symmetric residual in comparable pixel units mitigates collapsed transforms.
    ratio=np.linalg.norm(np.ptp(b,axis=0))/max(np.linalg.norm(np.ptp(a,axis=0)),1e-8)
    e2=(eb**2+(ea*ratio)**2)*.5
    w=(np.maximum(1-e2/scale**2,0)+np.maximum(1-e2/(scale*.5)**2,0))*.5
    # A low-support model must cover useful extent in both images.
    def spread(x):
        mean=np.average(x,axis=0,weights=w)
        d=x-mean;cov=(d.T*w)@d/w.sum()
        return min(1.,max(1e-9,np.linalg.det(cov)/max(np.linalg.det(np.cov(x.T)),1e-9)))**.25
    if np.count_nonzero(w)<4:return -np.inf
    cover=np.sqrt(spread(a)*spread(b))
    if np.ptp(q): 
        order=np.argsort(q,kind='stable');r=np.empty(len(q));r[order]=np.linspace(0,1,len(q))
        prior=.5+np.exp(-1.8*r)
    else:prior=np.ones(len(q))
    # Coverage regularization softens when the support is already abundant.
    exponent=power*max(0.,1.-min(1.,w.sum()/len(a)*4))
    return float((w@prior)*max(cover,.05)**exponent)

def estimate(a,b,q,seed,scale=5.,k=16,variant="graph",refinement=True,power=.5):
    if variant!="adaptive":return _estimate_r4(a,b,q,seed,scale,k,variant,refinement,power)
    _,ix=np.unique(np.round(np.c_[a,b],5),axis=0,return_index=True);ix=np.sort(ix)
    a=a[ix];b=b[ix];q=q[ix]
    n=len(a)
    if n<4:return None
    r4,_=graph_rank(a,b,q,4);r8,_=graph_rank(a,b,q,8);r16,_=graph_rank(a,b,q,16)
    identity=np.arange(n)
    props=[(r4,cv2.USAC_PROSAC,scale,3000),(r8,cv2.USAC_PROSAC,scale,3000),
           (r16,cv2.USAC_PROSAC,scale,3000),(identity,cv2.USAC_MAGSAC,scale,4000),
           (identity,cv2.USAC_DEFAULT,max(1.5,scale*.5),3000),
           (r4[:max(12,n//4)],cv2.USAC_MAGSAC,scale,2000),
           (r8[:max(12,n//4)],cv2.USAC_MAGSAC,scale,2000)]
    best=None;score=-np.inf
    for j,(order,mode,t,budget) in enumerate(props):
        cv2.setRNGSeed(seed+j)
        try:H,_=cv2.findHomography(a[order],b[order],mode,float(t),maxIters=budget,confidence=.999)
        except cv2.error:continue
        if H is None:continue
        for step in range(2):
            s=combined_score(H,a,b,q,scale,power)
            if s>score:best=H;score=s
            if step==0 and refinement:
                try:
                    e=residual(H,a,b);d=e[e<scale]
                    adaptive=max(1.5,min(scale,2.8*np.median(d))) if len(d) else scale
                    H=refine(H,a,b,adaptive)
                except (ValueError,np.linalg.LinAlgError,FloatingPointError):break
    return best
