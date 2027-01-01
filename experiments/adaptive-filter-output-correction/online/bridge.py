"""Cross-fitted local score. Only finite input memory is required of the clean source.
No constraint on reported predictions. This development implementation computes a report at a frame boundary.
"""
from direction import *
def toe_mv(a,x):
    # A b at row i is sum_j a_j b_{m-1+i-j}; A^T x=conv(x,flip(a)).
    return np.convolve(np.convolve(x,a[::-1]),a,mode='valid')
def certificate(e,a,p,c,exact=False):
    # p'v <= c ||A^T v||. Use two separate lower bounds, never zero by squaring a negative score.
    cp=float(p@e)
    if cp<=0 or c<=0:return [0.]*3
    y=np.convolve(e,a[::-1])
    qx=c*c*np.convolve(y,a,mode='valid')
    d=cp*cp-c*c*(y@y)
    if d<=0:return [0.]*3
    op2=float((c*np.abs(np.fft.rfft(a,len(y))).max())**2)
    pp=p@p
    tri=(cp-c*np.linalg.norm(y))/(math.sqrt(pp)+math.sqrt(op2))
    h=cp*p-qx
    hh=h@h
    first=d/(math.sqrt(hh)+math.sqrt(hh+op2*d))
    # H=pp' - c^2 A A' >= pp'-op2 I. Replace only the quadratic remainder.
    # For s>op2, d - 2h'w + (p'w)^2 - op2||w||^2 <= 0 implies
    # ||w||^2 >= (d - h'((s-op2)I+pp')^-1 h)/s.
    ort=max(0.,hh-(p@h)**2/pp);para=hh-ort
    def val(t):
        return (d-ort/t-para/(t+pp))/(t+op2)
    lo=0.;hi=4*hh/d+4*math.sqrt(op2*hh/d)+pp
    for _ in range(22):
        t=(lo+hi)*.5
        if (ort/t**2+para/(t+pp)**2)*(t+op2)+ort/t+para/(t+pp)>d:lo=t
        else:hi=t
    simple=max(tri,first,math.sqrt(max(0.,val(hi))))
    if not exact:return [tri,simple,simple]
    n=len(e)
    lag=c*c*np.correlate(a,a,'full')[len(a)-1:]
    K=np.outer(p,p)
    for j,z in enumerate(lag[:n]):
        ii=np.arange(n-j);K[ii,ii+j]-=z
        if j:K[ii+j,ii]-=z
    vals,Q=np.linalg.eigh(K)
    a2=(Q.T@h)**2
    def f(s):
        return (d-(a2/(vals+s)).sum())/s
    lo=max(0.,-vals[0]);hi=max(hi+lo,2*lo)
    for _ in range(36):
        s=(lo+hi)*.5
        if (a2/(vals+s)**2).sum()*s+(a2/(vals+s)).sum()>d:lo=s
        else:hi=s
    sharp=math.sqrt(max(0.,f(hi)))
    assert sharp>=simple-1e-6*(1+simple),(sharp,simple,tri)
    return [tri,simple,max(simple,sharp)]
def fit(z,d,t,k,m):
    if t<m-1 or t+k>len(z):return None
    H=sw(z[t-m+1:t+k],m)[:,::-1].copy()
    G=H.T@H
    if G.trace()<=0:return None
    return np.linalg.solve(G+np.eye(m)*(.001*G.trace()/m),H.T@d[t:t+k])
def score(z,d,e,start,end,m,rs,tail,train,gap,style,exact=False,privileged=None):
    # Include all reference lag contributions of the scored output rows.
    left=start-m+1;right=end+gap # innovations left,...,right-1, last is endpoint
    if left<1 or right>len(z):return np.zeros(3)
    prev=fit(z,d,left-train,train,m)
    after=fit(z,d,right+m-2,train,m)
    if prev is None or after is None:return np.zeros(3)
    a=after-prev
    if privileged is not None:a=privileged
    if style=='pre':
        a=a-.6*np.r_[a[1:],0.]
    elif style=='low':
        a=np.convolve(a,.6**np.arange(12))[:m]
    assert len(a)==m
    if not a@a:return np.zeros(3)
    x=z[left:right];lag=z[left-1:right-1]
    # Use a conservative two-dimensional beta tail. A scalar one-sided test can be sharper.
    width=angular(len(x)-1,2,tail)+max(abs(k) for k in rs)**gap
    vs=[]
    for r in rs:
        xi=x-r*lag
        p=np.convolve(xi[:len(x)-gap],a,mode='valid')
        assert p.shape==(end-start,)
        c=width*np.linalg.norm(xi)
        vs.append(certificate(e[start:end],a,p,c,exact))
    return np.min(vs,axis=0)
def panel(z,d,y,b,*,q=8,n=4096,m=32,train=256,gap=24,style='raw',exact=False,stride=None,priv=None):
    assert len(z)==len(d)==len(y)
    delta=weights(q)
    rs=rho_set(z[-n:],.15*delta)
    e=d-y
    offset=len(z)-n
    intervals=[(max(offset+m-1,offset+i),offset+i+b) for i in range(0,n-b+1,stride or b)]
    bounds=np.array([score(z,d,e,l,r,m,rs,.85*delta/len(intervals),train,gap,style,exact,priv) for l,r in intervals])
    return bounds
