from study import *
from closed import *
def ar(gen,N,rho):
    e=gen.standard_normal(N)
    e[1:]*=math.sqrt(1-rho*rho)
    for j in range(1,N):e[j]+=rho*e[j-1]
    return e
def unit(gen,m):
    h=gen.standard_normal(m)
    return h/np.linalg.norm(h)
def fval(x):
    return float(x) if np.isfinite(x) else None
def sample(g,z,parts=1):
    gen=np.random.default_rng(np.random.SeedSequence([g,13971,z]))
    r,h=[(0.,0.),(.6,.7),(.8,.5),(-.9,.3),(.9,.9)][z]
    N=16384;m=32
    u=ar(gen,N,r);v=ar(gen,N,h)*.15;d=v.copy();truth=unit(gen,m)
    X=sw(u,m)[:,::-1].copy()
    d[m-1:]+=X@truth
    out={}
    for n in (4096,8192,16384):
        q=tube2(u[:n],d[:n],m,.05/(8*9),parts=parts)
        L=n-m+1
        if q is None:
            out[str(n)]=None;continue
        dist=np.linalg.norm(q.Q.T@v[m-1:n])
        w=q.estimate
        a=unit(gen,m)
        far=w+.15*a
        good=q.live(X[:L]@w)
        bad=q.live(X[:L]@far)
        out[str(n)]={'radius':fval(good[1]),'actual':dist/math.sqrt(L),'farLo':bad[0],
             'safe':int(good[1]<=.05),'alarm':int(bad[0]>.05),
             'miss':int(dist>q.radius+1.e-8),'finite':int(np.isfinite(q.radius)),
             'simple':fval(q.diagnostics[1]/math.sqrt(L)),'tri':fval(q.diagnostics[2]/math.sqrt(L)),
             'baselinePass':int(q.diagnostics[1]/math.sqrt(L)<=.05),'gain':q.diagnostics[3],
             'triPass':int(q.diagnostics[2]/math.sqrt(L)<=.05)}
    return out
if __name__=='__main__':
    id=sys.argv[1];plan=read(D/(id+'.plan.json'));groups=plan['groups']
    rows=[[sample(i,j,plan['parts']) for j in range(5)] for i in range(groups)]
    summary={};metrics={}
    for n in ('4096','8192','16384'):
        summary[n]=[]
        for j in range(5):
            a=[t[j][n] for t in rows]
            result={}
            for k in ('gain','finite','miss','safe','alarm','actual','radius','simple','tri','baselinePass','triPass'):
                vals=[u[k] if u else 0 for u in a if (u and u[k]!=None) or (not u and k in ('finite','safe','alarm','miss'))]
                result[k]=float(np.mean(vals)) if vals else None
            summary[n].append(result)
        for k in ('finite','miss','safe','alarm','baselinePass','triPass'):
            metrics[n+'_'+k]=float(np.mean([s[k] for s in summary[n]]))
    output(id,{'metrics':metrics,'table':summary},rows)
