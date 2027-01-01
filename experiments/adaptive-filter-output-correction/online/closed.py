"""FIR realized-error confidence ball. No noise calibration, assumed variance or fitted coefficient prior."""
from tube import Region
from direction import *
def series(a,r,m):
    # a contains the first m lags of the symmetrized (cross-)autocorrelation of two paths
    # followed by further lags contracted in a single Horner tail kept at entry m-1.
    z=a.copy()
    for k in range(m-2,-1,-1):z[...,k]+=r*z[...,k+1]
    z[...,0]=(2*z[...,0]-a[...,0])/(1-r*r)
    for k in range(1,m):z[...,k]+=r*z[...,k-1]
    return z
def fourier(x,r,m):
    # finite linear lag correlations, no end wrapping
    n=len(r);L=1<<(2*n-2).bit_length()
    a=np.fft.rfft(r,L)
    auto=np.fft.irfft(a.conj()*a,L)[:n]
    b=np.fft.irfft(np.fft.rfft(x,L)*a.conj(),L,axis=-1) if x is not None else None
    if b is None:return auto[None,:]
    return np.vstack([auto,.5*(b[:,:n]+np.roll(b[:,::-1],1,axis=1)[:,:n])])
def midpoints(rs,parts):
    # uniform in Fisher z to keep the multiplicative AR difference small
    return np.tanh(np.linspace(*np.arctanh(rs),parts+1))
def mixture(u,rs):
    a=u[1:-1]@u[1:-1];b=u[1:]@u[:-1];c=u@u
    return np.maximum(0.,(a*rs-2*b)*rs+c)/len(u)
def profile(Q,r,grid,m):
    # r is a unit residual; every lag enters the exact observed autocovariance.
    ac=fourier(Q.T,r,m)
    k=ac.shape[1]
    # Short tails can be safely bounded or calculated. Use all rows here.
    A=np.broadcast_to(ac[:,:m],(len(grid),m+1,m)).copy()
    A[:,:,m-1]=np.power(grid[:,None],np.arange(k-m+1))@ac[:,m-1:].T
    A=series(A,grid[:,None],m)
    W=np.broadcast_to(np.eye(m),(len(grid),m,m)).copy()
    i=np.arange(m-1)
    W[:,i+1,i]=-grid[:,None]
    W[:,-1,-1]=np.sqrt(1-grid**2)
    idx=np.abs(np.subtract.outer(np.arange(m),np.arange(m)))
    H=W.transpose(0,2,1)[:,None]@A[:,:,idx]@W[:,None]
    mat=H[:,1:].reshape(len(grid),m,-1)
    cross=np.sqrt(np.maximum(0.,np.linalg.eigvalsh(mat@mat.transpose(0,2,1))[:,-1]))
    ref=np.maximum(0.,np.linalg.eigvalsh(H[:,0])[:,-1])
    return ref,cross
def bern(T,A,x):
    # A<=T, both bound centered Gaussian quadratic scales. Positive MGF optimized Chernoff.
    # With s>1 solve s-1-log s=2x A/T. Right bracket from the Laurent-Massart inequality.
    t=x*np.minimum(T,A)/T
    l=np.ones_like(t);r=1+2*np.sqrt(t)+2*t
    for _ in range(24):
        mid=(l+r)/2
        mask=mid-1-np.log(mid)<2*t
        l=np.where(mask,mid,l);r=np.where(mask,r,mid)
    return r*T
def tube2(u,d,m,delta,parts=6):
    u=np.asarray(u,float);d=np.asarray(d,float)
    if u.ndim!=1 or u.shape!=d.shape or not np.isfinite(u).all() or not np.isfinite(d).all():
        raise ValueError('finite u,d of equal length')
    n=len(u)
    if not isinstance(m,int) or m<2 or m>256 or n<2*m or not 0<delta<.5 or not isinstance(parts,int) or parts<1:
        raise ValueError('m in [2,256], n>=2m, parts>=1 and 0<delta<.5')
    X=sw(u,m)[:,::-1].copy()
    y=d[m-1:]
    rs=rho_set(u,.2*delta)
    if max(map(abs,rs))>=1. or np.linalg.cond(X)>1.e9:return None
    Q,R=np.linalg.qr(X,mode='reduced')
    inv=np.linalg.inv(R)
    anchor=Q.T@y;res=y-Q@anchor
    size=np.linalg.norm(res)
    knots=midpoints(rs,parts);knots[0]=rs[0];knots[-1]=rs[1]
    lo=knots[:-1];hi=knots[1:]
    center=.5*(lo+hi)
    M=np.maximum(abs(lo),abs(hi))
    tau=m-1+(1+M)/(1-M)
    # T_r in the input-whitening metric. Chord majorization of the spectral density.
    idx=np.abs(np.subtract.outer(np.arange(m),np.arange(m)))
    tm=np.power(knots[:,None,None],idx)/(1-knots[:,None,None]**2)
    norms=np.linalg.eigvalsh(inv.T@tm@inv)[:,-1]
    gain=np.maximum(norms[:-1],norms[1:])*(1+(.5*(hi-lo)/(1-M))**2)
    ratio=mixture(u,knots)
    k=gain*np.maximum(ratio[1:],ratio[:-1])
    # Covariance of the score in the population whitened coordinates.
    # Relative spectra at the center and the true value.
    base,cross=profile(Q,res/size if size else res,center,m)
    up=np.maximum((1-center)/(1-hi),(1+center)/(1+lo))
    down=np.maximum((1-lo)/(1-center),(1+hi)/(1+center))
    inflate=(up*down)**2
    x=math.log(1/(.8*delta))
    # Initial bound on ||theta||/||observed residual||. A poor input gives infinity, never a silent pass.
    rate=k*bern(tau,tau,x)
    init=np.sqrt(np.where(rate<1,rate/np.maximum(1.e-300,1-rate),np.inf))
    a=init.copy();t=init.copy()
    for _ in range(12):
        for v,sharp in ((a,True),(t,False)):
            ok=np.isfinite(v)
            z=v[ok];s=tau[ok];f=inflate[ok];T=s*(1+z*z)
            # Two upper bounds. Only the complete quadratic, not its mixed term alone,
            # is multiplied by the covariance change factor.
            A=(np.sqrt(base[ok]*f)+np.sqrt(s)*z)**2
            if sharp:
                g=m-1+(1+abs(center[ok]))/(1-abs(center[ok]))
                A=np.minimum(A,f*(base[ok]+2*cross[ok]*z+g*z*z))
            v[ok]=np.minimum(z,np.sqrt(k[ok]*bern(T,A,x)))
    bnd=[float(np.max(v))*size if np.isfinite(v).all() else math.inf for v in (a,init,t)]
    return Region(Q,inv,anchor,rs,np.array([*bnd,float(rate.max())]),size)
