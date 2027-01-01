"""Errors-in-variables mixture/geometry branch; same point inputs and budget."""
import numpy as np
from scipy.optimize import least_squares
import adaptive
from candidate import apply,normalize

def mahal(H,a,b):
    p=apply(H,a);d=a@H[2,:2]+H[2,2]
    with np.errstate(divide='ignore',invalid='ignore',over='ignore'):
        J=(H[:2,:2][None]-p[:,:,None]*H[2,:2][None,None,:])/d[:,None,None]
        C=np.eye(2)[None]+J@J.transpose(0,2,1)
        c00=C[:,0,0];c01=C[:,0,1];c11=C[:,1,1];det=np.maximum(c00*c11-c01*c01,1e-12)
        rx,ry=(p-b).T
        # Cholesky-whitened forward residual, accounting for coordinate noise in both images.
        c0=np.sqrt(np.maximum(c00,1e-12));w0=rx/c0;w1=(ry-c01/c0*w0)/np.sqrt(det/np.maximum(c00,1e-12))
        logdet=np.log(det)
    e=np.nan_to_num(np.c_[w0,w1],nan=1e5,posinf=1e5,neginf=-1e5)
    logdet=np.nan_to_num(logdet,nan=100,posinf=100,neginf=0)
    return e,logdet

def mixture(H,a,b,area,scales=(.35,.7,1.4,2.8,5.6),smax=8.):
    if H is None or not np.isfinite(H).all():return -np.inf,np.zeros(len(a)),1.
    e,ld=mahal(H,a,b);e2=np.sum(e**2,axis=1);uniform=1/max(area,1.0)
    best=(-np.inf,np.zeros(len(a)),1.)
    for s0 in scales:
        s=s0;p=np.clip(np.mean(e2<(2.5*s)**2),.02,.98)
        for j in range(5):
            li=np.log(p)-np.log(2*np.pi*s*s)-.5*ld-.5*e2/s**2
            lo=np.log1p(-p)+np.log(uniform);logp=np.logaddexp(li,lo);w=np.exp(li-logp)
            p=np.clip(w.mean(),.005,.995);s=np.clip(np.sqrt(np.sum(w*e2)/(2*max(w.sum(),1e-12))),.18,smax)
        li=np.log(p)-np.log(2*np.pi*s*s)-.5*ld-.5*e2/s**2
        lo=np.log1p(-p)+np.log(uniform);lp=np.logaddexp(li,lo);w=np.exp(li-lp)
        score=float(np.sum(lp-np.log(uniform)))
        if score>best[0]:best=(score,w,s)
    return best
def nonlinear(H,a,b,w,sym=False):
    ids=w>1e-4
    if ids.sum()<5:return H
    an,Ta=normalize(a[ids]);bn,Tb=normalize(b[ids])
    N=Tb@H@np.linalg.inv(Ta)
    if abs(N[2,2])<1e-9:return H
    p=(N/N[2,2]).ravel()[:8];sw=np.sqrt(w[ids]);Ti=np.linalg.inv(Ta);Bi=np.linalg.inv(Tb)
    def fun(p):
        M=Bi@np.r_[p,1.].reshape(3,3)@Ta
        e,ld=mahal(M,a[ids],b[ids])
        return (e*sw[:,None]).ravel()
    fit=least_squares(fun,p,max_nfev=25)
    return Bi@np.r_[fit.x,1.].reshape(3,3)@Ta
def estimate(*a,**kw):
    oldm=adaptive.mixture;oldn=adaptive.nonlinear
    try:
        adaptive.mixture=mixture;adaptive.nonlinear=nonlinear
        return adaptive.estimate(*a,**kw)
    finally:
        adaptive.mixture=oldm;adaptive.nonlinear=oldn
