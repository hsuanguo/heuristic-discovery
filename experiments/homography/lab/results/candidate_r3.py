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
