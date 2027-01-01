from arena import *
from integer import *
def sample(seed,g):
    row,reg,*_=cal(seed,g)
    m=32;N=1024
    U=seedseq(seed,g,'in');V=seedseq(seed,g,'noise')
    h=np.array(row['truth']);rhos=sum(reg.rho)/2
    u=ar(U,N,.25);v=.15*ar(V,N,.45)
    a=enclose(reg.estimate,reg.inv,reg.radius,rhos)
    out={}
    for bits in (8,12,16):
        scale=1<<(bits-4)
        x=np.zeros(m,dtype=np.int64);w=reg.estimate
        G=IntGuard(a,bits);q=G.hi
        err=base=adj=0.;gap=0;clips=0;peak=0
        for t in range(N):
            x[1:]=x[:-1];x[0]=round(u[t]*scale)
            x[0]=max(G.lo,min(q,int(x[0])))
            f=float(h@x)
            b=float(w@x)
            target=f+v[t]*scale
            w=w+.35*x*((target-b)/(.01*scale**2+x@x))
            b0=max(G.lo,min(q,round(b)))
            clips+=b0!=round(b)
            z=G.step(x[0],b0)
            base+=(b0-f)**2;err+=(z-f)**2
            adj+=int(z!=b0)
            gap=max(gap,err+G.E-base)
            peak=max(peak,(G.H**2<<(2*a.P)).bit_length(),(a.k*a.k*G.T).bit_length())
        out[str(bits)]={'gain':10*math.log10(base/err),'rate':adj/N,'bad':int(gap>1.e-7*scale*scale),
          'width':peak,'saturation':clips}
    return out
if __name__=='__main__':
    id=sys.argv[1];plan=read(D/(id+'.plan.json'));groups=plan['groups'];seed=read(D/(id+'.seed.json'))['seed']
    rows=[sample(seed,g) for g in range(groups)]
    metrics={k+name:float((max if name=='width' else np.mean)([r[k][name] for r in rows])) for k in rows[0] for name in rows[0][k]}
    output(id,{'metrics':metrics,'groups':groups},rows)
