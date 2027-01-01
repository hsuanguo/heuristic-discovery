"""Two-sided bounds for fixed FIR segments. Gaussian reference, arbitrary independent disturbances.
Development and production algorithms use no true weights, noise or AR coefficients.
"""
from direction import *
from dataclasses import dataclass
def acorr(x,k):
    return np.array([x[j:]@x[:len(x)-j] for j in range(k)])
def ar_cov(x,r):
    """First len(x) rows of finite Toeplitz T_ij=r^abs(i-j)/(1-r^2). Vector or matrix."""
    h=x.copy()
    for i in range(1,len(x)):h[i]+=r*h[i-1]
    h[-1]/=1-r*r
    for i in range(len(x)-2,-1,-1):h[i]+=r*h[i+1]
    return h
def moments(z,res,rho,m):
    # T applied to padded residual once, center plus both shifts account for symmetry.
    p=len(res)
    h=ar_cov(np.pad(res,m-1),rho)
    yy=sw(h,2*m-1)
    sym=(yy[:,m-1:]+yy[:,m-1::-1])*.5
    return sym.T@res,z.T@sym
def gain(G,r,J=4096):
    # Upper bound on max_omega sum_ij Gij exp(i(i-j)w)/|1-r exp(iw)|^2
    d=np.array([np.trace(G,k) for k in range(len(G))])
    z=d.copy();z[0]*=.5
    g=2*np.fft.rfft(z,2*J).real
    den=(1-r)**2+2*r*(1-np.cos(np.arange(J+1)*np.pi/J))
    value=(g/den).max()
    d[1]+=value*r
    bound=(np.arange(len(G))**2)@np.abs(d)
    return value+bound*(np.pi/(2*J))**2/(1-abs(r))**2
def envelope(u,rs,r):
    # Two inflated endpoints. The Toeplitz ratio is maximized at zero or pi.
    a=u[1:-1]@u[1:-1];b=u[1:]@u[:-1];c=u@u
    def eval_at(x):return (a*x-2*b)*x+c
    return max(eval_at(x)*max((1-r)/(1-x),(1+r)/(1+x))**2 for x in rs)
def bounds(a,b,c):
    """x>=0 with x^2 <= a + 2 b x + c x^2"""
    if c>=1:return math.inf
    return (b+math.sqrt(max(0.,b*b+(1-c)*a)))/(1-c)
def tube(u,d,m,delta,parts=1):
    u=np.asarray(u,float);d=np.asarray(d,float)
    if u.ndim!=1 or len(u)!=len(d) or not np.isfinite(u).all() or not np.isfinite(d).all():
        raise ValueError('finite u,d of equal length')
    n=len(u);L=n-m+1
    if m<2 or m%2 or n<2*m or m>512 or not (0<delta<.5) or not isinstance(parts,int) or parts<1:
        raise ValueError('even m in [2,512], n>=2m and 0<delta<.5 are required')
    x=sw(u,m)[:,::-1].copy()
    y=d[m-1:]
    rs=rho_set(u,delta*.25)
    if max(map(abs,rs))>=1. or np.linalg.cond(x)>1.e9:return None
    Q,R=np.linalg.qr(x,mode='reduced')
    inv=np.linalg.inv(R)
    anchor=Q.T@y;res=y-Q@anchor
    err=np.linalg.norm(res)
    # Norm upper using the angular pivot in the m-column lag span of the true v.
    crit=angular(n,m,.75*delta)**2
    idx=np.abs(np.subtract.outer(np.arange(m),np.arange(m)))
    grid=np.linspace(*rs,parts+1)
    all_bounds=[]
    for lo,hi in zip(grid,grid[1:]):
        r=(lo+hi)/2
        b2=crit*envelope(u,(lo,hi),r)
        h,b=moments(Q,res,r,m)
        H=inv.T@h[idx]@inv
        mix=inv.T@b[:,idx]@inv
        M=mix.reshape(m,-1)
        weight=max(0.,np.linalg.eigvalsh(H)[-1])
        kappa=math.sqrt(max(0.,np.linalg.eigvalsh(M@M.T)[-1]))
        K=gain(inv@inv.T,r)
        c=b2*K
        # Return the tighter bound. Each line follows on the same event.
        tri=math.sqrt(b2*weight)/(1-math.sqrt(c)) if c<1 else math.inf
        tight=bounds(b2*weight,b2*kappa,c)
        simple=math.sqrt(c/(1-c))*err if c<1 else math.inf
        all_bounds.append((min(simple,tri,tight),simple,tri,tight,c,math.sqrt(b2*weight)))
    out=np.max(all_bounds,axis=0)
    return Region(Q,inv,anchor,rs,out,err)
@dataclass
class Region:
    Q:np.ndarray
    inv:np.ndarray
    anchor:np.ndarray
    rho:tuple
    diagnostics:np.ndarray
    residual:float
    @property
    def radius(self):return self.diagnostics[0]
    @property
    def estimate(self):return self.inv@self.anchor
    def decompose(self,y):
        if np.shape(y)!=(len(self.Q),) or not np.isfinite(y).all():
            raise ValueError('one finite prediction per scored row')
        h=self.Q.T@y
        return np.linalg.norm(y-self.Q@h),np.linalg.norm(self.anchor-h)
    def live(self,y):
        d,a=self.decompose(y)
        t=math.sqrt(len(self.Q))
        return math.hypot(d,max(0.,a-self.radius))/t,math.hypot(d,a+self.radius)/t
    def frozen(self,w):
        if np.shape(w)!=(len(self.anchor),) or not np.isfinite(w).all():raise ValueError('invalid weights')
        a=np.linalg.norm(self.estimate-w)
        r=np.linalg.norm(self.inv,ord=2)*self.radius
        return max(0.,a-r),a+r
    def contrast(self,y,z):
        # true mean square loss at y minus that at z
        self.decompose(y);self.decompose(z)
        v=self.Q.T@(y-z)
        s=((y-z)@(y+z)-2*self.anchor@v)/len(y)
        t=2*self.radius*np.linalg.norm(v)/len(y) if np.isfinite(self.radius) else math.inf
        return s-t,s+t
