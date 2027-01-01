"""Independent identities for calibration, exact-integer support, prefix causality and sharpness."""
from study import *
from prefix import PrefixGuard
from integer import IntGuard,Shape,enclose
from queries import Queries
from closed import *
from tube import moments,ar_cov
from fractions import Fraction
sys.path.insert(0,str(HERE.parent/'mismatch/deploy'))
from dcs import Filter
def norm(x):return float(np.linalg.norm(x))
def normunit(x):return x/max(norm(x),1.e-100)
def lags(m):return np.abs(np.subtract.outer(np.arange(m),np.arange(m)))
def triangular(m,r):
    W=np.eye(m)
    W[np.arange(1,m),np.arange(m-1)]=-r
    W[-1,-1]=math.sqrt(1-r*r)
    return W
def cov(m,r):return r**lags(m)/(1-r*r)
def lift(v,m):
    return sw(np.pad(v,m-1),m).copy()
def calibrate(gen):
    gap=0.;overs=0.;tested=0
    for m in (2,3,7,12):
        n=131;L=n-m+1
        u=gen.normal(size=n);d=gen.normal(size=n)
        X=sw(u,m)[:,::-1].copy()
        Q,R=np.linalg.qr(X,mode='reduced');res=d[m-1:]-Q@(Q.T@d[m-1:])
        grid=np.array([-.8,-.25,.0,.45,.85])
        base,cross=profile(Q,res,grid,m)
        ac=fourier(Q.T,res,m)
        Z=lift(res,m)
        for k,r in enumerate(grid):
            T=cov(n,r);W=triangular(m,r)
            G=W.T@Z.T@T@Z@W
            expected=np.linalg.eigvalsh(G)[-1]
            B=np.array([W.T@lift(v,m).T@T@Z@W for v in Q.T])
            B=(B+B.transpose(0,2,1))*.5
            test=norm(B.reshape(m,-1))
            h,b=moments(Q,res,r,m)
            true_cross=np.linalg.svd(B.reshape(m,-1),compute_uv=False)[0]
            gamma=np.array([ac[:,j] for j in range(m)]).T.copy()
            gamma[:,-1]=ac[:,m-1:]@(r**np.arange(L-m+1))
            y=series(gamma,r,m)
            err=max(norm(np.eye(m)-W.T@cov(m,r)@W),norm(h-y[0]),norm(b-y[1:]),abs(base[k]-expected),abs(cross[k]-true_cross),
                norm(u@Z-X.T@res),norm(ar_cov(u,r)-T@u))
            gap=max(gap,err/(1+norm(G)))
        for l,h in [(-.92,-.58),(-.12,.23),(.87,.949)]:
            M=max(abs(l),abs(h));center=(l+h)*.5
            J=np.linalg.inv(R)
            upto=max(np.linalg.eigvalsh(J.T@cov(m,v)@J)[-1] for v in (l,h))*(1+(.5*(h-l)/(1-M))**2)
            gain=max((1-center)/(1-h),(1+center)/(1+l))**2*max((1-l)/(1-center),(1+h)/(1+center))**2
            G0=triangular(m,center)
            for _ in range(12):
                r=gen.uniform(l,h);s=gen.normal(size=m)
                shape=norm(s)
                x=res+Q@s;Z=lift(x,m);W=triangular(m,r)
                G=W.T@Z.T@cov(n,r)@Z@W
                projected=Z@G0
                upper=gain*np.linalg.eigvalsh(projected.T@cov(n,center)@projected)[-1]
                violation=max(np.linalg.eigvalsh(G)[-1]-upper,np.linalg.eigvalsh(J.T@cov(m,r)@J)[-1]-upto,
                   np.trace(G)-(m-1+(1+M)/(1-M))*(x@x))
                overs=max(overs,violation);tested+=1
    assert gap<2.e-9 and overs<1.e-8,(gap,overs)
    return {'matrixGap':float(gap),'envelopeExcess':float(overs),'enclosures':tested}
def comparisons(gen):
    radius=0.;checks=0;worst=0.
    for m in (1,2,5,13):
        for t in (1,3,35):
            X=gen.normal(size=(t,m));c=gen.normal(size=m)
            inv=gen.normal(size=(m,m));q=Queries(c,inv,.35)
            for code in range(4):
                y=gen.normal(size=t) if code else X@c;z=gen.normal(size=t)
                lo,hi=q.rms(X,y);a,b=q.difference(X,y,z,defect=.03,variation=.2)
                # Construct extremal vectors. This checks the support value, not just the sign.
                d=z-y;p=X.T@d
                S=np.cumsum((d[:,None]*X)[::-1],axis=0)[::-1]
                at=np.argmax(np.linalg.norm(S,axis=1))
                for sign,want in [(-1,a),(1,b)]:
                    h=c+inv@(.35*sign*normunit(inv.T@p))
                    f=X@h+sign*normunit(d)*.03*np.sqrt(t)
                    f[at:]+=X[at:]@(.2*sign*normunit(S[at]))
                    actual=float(np.mean((y-f)**2-(z-f)**2))
                    worst=max(worst,abs(actual-want)/(1+abs(actual)))
                for j in range(25):
                    h=c+inv@(.35*gen.random()*normunit(gen.normal(size=m)))
                    direct=norm(X@h-y)/math.sqrt(t)
                    radius=max(radius,lo-direct,direct-hi);checks+=1
            lo,hi=q.rms(X,X@c)
            assert lo<1.e-9 and abs(hi-.35*np.linalg.norm(X@inv,2)/math.sqrt(t))<1.e-6
    assert worst<1.e-8 and radius<1.e-8,(radius,worst)
    return {'queryGap':worst,'queryExcess':radius,'queryChecks':checks}
def stream(gen):
    trials=[]
    for m in (2,4,8,16):
        for i in range(4):
            h=gen.normal(size=m)*.25
            R=gen.normal(size=(m,m))*.03
            raw=gen.normal(size=(180,3)).tolist()
            for j in range(len(raw)):
                if j%2==0:raw[j][2]=None
            trials.append(dict(h=h.tolist(),R=R.tolist(),radius=.15,options={'variation':(i%2)*.08,'energy':(i//2)*.05},raw=raw))
    js=json.loads(subprocess.check_output(['node','alg_fixture.mjs'],input=json.dumps(trials).encode()))
    gap=0.;total=0;excess=0.
    for obj,answers in zip(trials,js['answers']):
        h=np.array(obj['h']);m=len(h);R=np.array(obj['R'])
        guard=PrefixGuard(h,R,obj['radius'],**obj['options'])
        ref=Filter(m)
        p=[np.zeros(m)];tot=0.;XX=[];b=[];z=[]
        for j,(u,d,target) in enumerate(obj['raw']):
            b0=ref.step(u,d);z0=guard.step(u,b0,target)
            values=[b0,z0,guard.H,guard.E,guard.gain_lower,guard.error_lower()]
            gap=max(gap,norm(np.array(answers[j])-values)/(1+norm(values)))
            x=guard.x.copy();XX.append(x);b.append(b0);z.append(z0)
            p.append(p[-1]+(z0-b0)*x)
            D=np.max(np.linalg.norm(np.asarray(p)-p[-1],axis=1))
            if D>guard.width+1.e-9:raise AssertionError('box')
            tot+=(z0-b0)**2
            assert guard.gain_lower>=tot-1.e-8
            if j%11==0:
                exact=Queries(h,R,obj['radius']).difference(XX,b,z,guard.energy/math.sqrt(j+1),guard.variation)
                excess=max(excess,guard.gain_lower-exact[0]*(j+1))
            total+=1
    # The startup obstruction, followed by a genuinely mixed prefix.
    c=PrefixGuard([0.],[[1.]],1.)
    assert all(c.step(1.,b)==b for b in [.5,-.5,.9,-.9]*20)
    y1=c.step(1.,2.);y2=c.step(1.,-.5)
    assert 1<=y1<1.001 and abs(y2)<.001
    assert gap<1.e-8 and excess<=1.e-8,(gap,excess)
    return {'ticks':total,'prefixCases':len(trials),'jsNegatives':js['bad'],'pythonJsGap':gap,'supportExcess':excess}
def fixed(gen):
    allsteps=0;ratio=0.;margins=0;exact=0;active=0
    for bits in (8,12,16):
        for m in [1,2,8,32]:
            r=gen.uniform(-.91,.91)
            h=gen.normal(size=m)*.3;A=gen.normal(size=(m,m))*.015
            S=enclose(h,A,.2,r)
            T=cov(m,S.r/(1<<S.P));err=np.array(S.center)/(1<<S.B)-h
            check=np.sqrt(err@T@err)+.2*np.sqrt(np.linalg.eigvalsh(A.T@T@A)[-1])
            ratio=max(ratio,check/(S.k/2**S.B))
            assert ratio<=1+1.e-11
            for V in (0,4550):
                shape=Shape(S.center,S.k,S.r,S.B,S.P,V)
                g=IntGuard(shape,bits)
                p=[0]*m;scale=1<<S.B
                peak=prev_peak=0;E=0;H=0
                for j in range(128):
                    x=gen.integers(g.lo,g.hi+1,size=m).tolist()
                    b=int(gen.integers(g.lo,g.hi+1))
                    prop=int(gen.integers(g.lo,g.hi+1)) if j%2 else None
                    z=g.row(x,b,prop)
                    w=z-b
                    active+=int(w!=0)
                    assert g.lo<=z<=g.hi
                    inner=sum(t*s for t,s in zip(S.center,x))
                    H+=w*(inner-scale*z);E+=w*w
                    p=[p[i]+w*x[i] for i in range(m)]
                    P=sum(((p[i]<<S.P)-S.r*p[i+1])**2 for i in range(m-1))+((1<<(2*S.P))-S.r*S.r)*p[-1]**2
                    peak=max(peak,P)
                    assert (H,E,P,peak)==(g.H,g.E,g.T,g.peak)
                    a=(S.k+V)**2*P;bq=V*V*peak;L=(H*H<<(2*S.P))-a-bq
                    assert H>=0 and L>=0 and L*L>=4*a*bq
                    # The immediately farther integer must fail if the requested endpoint did not pass.
                    y=(inner+(1<<(S.B-1)))>>S.B if prop is None else prop
                    y=max(g.lo,min(g.hi,y))
                    if y!=z:
                        k=1 if y>z else -1
                        H2=H-w*(inner-scale*z)+(w+k)*(inner-scale*(z+k))
                        p2=[a+k*c for a,c in zip(p,x)]
                        P2=sum(((p2[i]<<S.P)-S.r*p2[i+1])**2 for i in range(m-1))+((1<<(2*S.P))-S.r*S.r)*p2[-1]**2
                        a=(S.k+V)**2*P2;bq=V*V*max(prev_peak,P2)
                        margin=(H2*H2<<(2*S.P))-a-bq
                        assert H2<0 or margin<0 or margin*margin<4*a*bq
                        margins+=1
                    prev_peak=peak
                    allsteps+=1
    return {'integerChecks':allsteps,'maximalInteger':margins,'changedInteger':active,'ellipsoidRatio':float(ratio)}
def negatives():
    g=PrefixGuard([0.,0.],np.eye(2),.3)
    h=IntGuard(Shape((0,0),0),8)
    checks=[lambda:g.step(1,math.inf),lambda:g.row([0],1),lambda:g.step(math.nan,1),
        lambda:PrefixGuard([0.],[[1.]],-1.),lambda:h.step(128,0),lambda:h.step(1,128),lambda:h.step(.1,0),
        lambda:Shape((1,),1,256),lambda:tube2(np.zeros(3),np.zeros(3),2,.05),
        lambda:tube2(np.zeros(16),np.ones(15),2,.05),lambda:Queries([1],[[1]],-1.)]
    for fn in checks:
        try:fn()
        except ValueError:pass
        else:raise AssertionError('invalid input accepted')
    assert h.count==g.count==0
    assert tube2(np.zeros(64),np.ones(64),3,.01) is None
    return {'pythonNegatives':len(checks)+1}
if __name__=='__main__':
    gen=np.random.default_rng(7759)
    result={}
    for test in (calibrate,comparisons,stream,fixed):
        result.update(test(gen))
    result.update(negatives())
    output(sys.argv[1],{'metrics':result})
