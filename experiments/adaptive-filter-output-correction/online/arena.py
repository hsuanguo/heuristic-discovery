from study import *
from closed import *
from radius_dev import ar,unit
def seedseq(seed,g,tag):
    code=hashlib.sha256((seed+'|'+str(g)+'|'+tag).encode()).digest()
    return np.random.default_rng(int.from_bytes(code,'little'))
def cal(seed,g,n=8192,m=32,rho=.6,eta=.45,sd=.15,alpha=.05):
    U=seedseq(seed,g,'calU');V=seedseq(seed,g,'calV');H=seedseq(seed,g,'h')
    h=unit(H,m)
    u=ar(U,n,rho);v=ar(V,n,eta)*sd;d=v.copy()
    X=sw(u,m)[:,::-1].copy()
    d[m-1:]+=X@h
    reg=tube2(u,d,m,alpha)
    assert reg is not None and np.isfinite(reg.radius)
    row=dict(truth=h.tolist(),center=reg.estimate.tolist(),inv=reg.inv.ravel().tolist(),radius=reg.radius,seed=seed+'|arena|'+str(g))
    return row,reg,u,v,d
def collect(rows):
    result={}
    for name in rows[0]:
        records=[t[name] for t in rows]
        M=np.array([r['mse'] for r in records])
        a={k:float(np.mean([r[k] for r in records])) for k in ['extra','worse','rate','instant']}
        a['violation']=np.mean([r['miss']>1.e-8 for r in records])
        a['worsePrefix']=np.mean([r['loss']>1.e-8 for r in records])
        a['gain']=np.mean(10*np.log10(M[:,0]/M[:,2]))
        a['clip']=np.mean(10*np.log10(M[:,1]/M[:,2]))
        a['mid']=np.mean(10*np.log10(M[:,0]/M[:,3]))
        result[name]=a
    return result
def simulate(requests):
    return json.loads(subprocess.check_output(['node','arena.mjs'],input=json.dumps(requests).encode('utf8')))
if __name__=='__main__':
    id=sys.argv[1];plan=read(D/(id+'.plan.json'));groups=plan['groups']
    seed=read(D/(id+'.seed.json'))['seed']
    args=[cal(seed,g)[0] for g in range(groups)]
    rows=simulate(args)
    summary=collect(rows)
    metrics={key+'.'+s:v for key in summary for s,v in summary[key].items()}
    output(id,{'metrics':metrics,'groups':groups},rows)
