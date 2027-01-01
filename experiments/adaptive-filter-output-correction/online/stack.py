"""A priori design. Independent Gaussian innovations, true disturbance fixed.
Full zero-extended convolution and a common filter across disjoint input stretches.
"""
from direction import *
def proj(b,a,w):
    m=len(a)
    return (sw(b,m,axis=1)@a[::-1])*w
def corrmat(e,m):
    # Columns i of A are dotting v with a shifted input, transpose convention.
    # A a stacks conv(v, a reversed), one row per innovation.
    return sw(np.pad(e,((0,0),(m-1,m-1))),m,axis=1).copy().reshape(-1,m)
def norm(x):return np.linalg.norm(x)
def gram(a,B):
    lag=np.correlate(a,a,'full')[len(a)-1:]
    T=np.zeros((B,B))
    for j,x in enumerate(lag[:B]):
        i=np.arange(B-j)
        T[i,i+j]=x;T[i+j,i]=x
    return T
def lower(e,p,Qe,qx,op):
    cp=np.sum(p*e)
    if cp<=0:return 0.,0.
    d=cp*cp-qx
    if d<=0:return 0.,0.
    pp=np.sum(p*p)
    tri=(cp-math.sqrt(qx))/(math.sqrt(pp)+math.sqrt(op))
    h=cp*p-Qe
    hh=np.sum(h*h)
    par=np.sum(p*h)**2/pp
    ort=max(0.,hh-par)
    lo=0.;hi=4*hh/d+4*math.sqrt(op*hh/d)+pp
    for _ in range(22):
        t=(lo+hi)*.5
        if (ort/t**2+par/(t+pp)**2)*(t+op)+ort/t+par/(t+pp)>d:lo=t
        else:hi=t
    best=max(0.,(d-ort/hi-par/(hi+pp))/(hi+op))
    return tri,max(tri,math.sqrt(best))
def exact_cone(e,p,q,vec):
    # static diagonalization of Q=D^(1/2) A A' D^(1/2) block-wise.
    # s>max(eig(Q)) => sI+pp'-Q positive definite.
    # Distance^2 >= ||e||^2-s e' (sI+pp'-Q)^-1 e.
    # Apply Sherman-Morrison with b=q/max(q), t=max(q)/s.
    scale=float(np.max(q))
    if scale<=0:return 0.
    E=e@vec;P=p@vec;W=E*P
    PP=P**2
    EE=E**2
    if np.sum(W)<=math.sqrt(max(0.,np.sum(q*EE))):return 0.
    shape=q/scale
    def ev(t):
        inv=1./(1.-shape*t)
        return t*(np.sum(W*inv)**2/(scale+t*np.sum(PP*inv))-np.sum(shape*EE*inv))
    l,h=0.,1.
    for _ in range(16):
        s=(h-l)/3
        if ev(l+s)<ev(h-s):l+=s
        else:h-=s
    return math.sqrt(max(0.,ev((h+l)/2)))
def prepared(s,e,cent,m,w):
    z=s[:,1:];x=s[:,:-1]
    b=z-cent*x
    # e may already be sign flipped
    A=corrmat(w*e,m)
    G=A.T@A
    r=A.T@b.ravel()
    g=np.trace(G)
    if not g>0:return None
    a=np.linalg.solve(G+np.eye(m)*g*1.e-10,r)
    an=norm(a)
    if an==0:return None
    a/=an
    return a,z,x,b,G,r
def evaluate(data,e,w,rs,cost,m,exact=True,regular=0):
    if data is None:return (0.,)*5
    a,z,x,b,G,r=data
    B=e.shape[1]
    if regular:a=np.linalg.solve(G+np.eye(m)*(np.trace(G)*regular/m),r);a/=norm(a)
    tau=angular(b.size,m,cost)
    energy=a@G@a
    peak=(a@r)/(math.sqrt(energy)*norm(b))
    if peak<=tau:return 0.,0.,0.,tau,peak
    Qe=w*np.array([np.convolve(np.convolve(u,a[::-1]),a,mode='valid') for u in w*e])
    op=float((np.abs(np.fft.rfft(a,B+m-1)).max()*np.abs(w).max())**2)
    args=[]
    for rho in rs:
        xi=z-rho*x
        p=proj(xi,a,w)
        c2=(tau*norm(xi))**2
        if np.sum(p*e)<=math.sqrt(c2*energy):return 0.,0.,0.,tau,peak
        args.append((p,c2))
    if exact:ev,V=np.linalg.eigh(gram(a,B)*np.outer(w,w))
    scores=[]
    for p,c2 in args:
        tri,cheap=lower(e,p,c2*Qe,c2*energy,c2*op)
        sharp=exact_cone(e,p,c2*ev,V) if exact else 0.
        scores.append((tri,cheap,max(cheap,sharp)))
    return (*map(float,np.min(scores,axis=0)),tau,peak)
def extract(z,e,offsets,b,m,signs,first):
    # keep the whole convolution, including references whose index precedes the scored rows
    # by at most m-1. Pad unscored *disturbances* by zeros.
    assert min(offsets)>=m and max(offsets)+b<=len(e)
    assert all(y-x>=b+m-1 for x,y in zip(offsets,offsets[1:]))
    s=np.array([z[t-m:t+b] for t in offsets])
    a=np.array([e[t:t+b]*sgn for t,sgn in zip(offsets,signs)])
    for u,t in zip(a,offsets):u[:max(0,first-t)]=0.
    return s,a
