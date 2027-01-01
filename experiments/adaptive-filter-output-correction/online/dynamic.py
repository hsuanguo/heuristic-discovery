from paired import *
from stack import prepared,evaluate,extract
from direction import rho_set,weights
from history import align,prepare,check
from folds import generate,evalfold,value
from switches import xy,trim,single
from frontier import levels
from variation import path
from delay import Blocks
m=32;n=4096;L=n-m+1
names=['motion','random','two','ramp','shared','zero']
def norm(x):return float(np.linalg.norm(x))
def agnostic(u,e,q):
    # Full, zero-extended lag operator; the first eligible sample is deliberately skipped to
    # obtain a whole set of observed one-step innovations for every lag.
    budget=weights(q)
    rs=rho_set(u,budget*.15)
    v=[]
    for t in range(0,n,256):
        i=max(t,m);size=t+256-i
        w=np.ones(size)
        s,y=extract(u,e,[i],size,m,[1],m-1)
        obj=prepared(s,y,.5*sum(rs),m,w)
        out=evaluate(obj,y,w,rs,budget*.85/16,m,exact=False)
        v.append(out[1])
    return norm(v)/math.sqrt(L)
def detect(full,prior):
    u,d,y,f=full
    res={}
    # Weighted rolling diagnostic hypotheses, each with its standalone error budget.
    for w,b in zip(prior,(4096,1024,512,256)):res['C'+str(b)]=float(w[-1])
    vals=[];overs=0.
    for t in range(8):
        a=slice(t*n,t*n+n)
        true=norm((f[a]-y[a])[m-1:])/math.sqrt(L)
        v=agnostic(u[a],d[a]-y[a],t+1)
        overs=max(overs,v-true)
        vals.append(v)
    res.update(agnostic=vals[-1],overshoot=overs)
    rs,segs=generate(u,d,y,256)
    res['fold']=value(evalfold(rs,segs,1024,256,shape=2.,decay=75.))
    past=align(u[:-n],d[:-n],y[:-n],history=3)
    plan=prepare(past,n,m,B=192,style='raw',decay=90.,weight=.4)
    res['history']=check(u[-n:],d[-n:]-y[-n:],u[-n-1],plan,m,8)
    return res
def block(obj,name):
    u,d,y,f=obj
    X,z=xy(u,y,m);clean=f[m-1:]
    R=norm(z-clean)/math.sqrt(L)
    r={'true':R}
    stages=list(path(X,z,2.,64,tolerance=.00005))
    bound=stages[-1]
    q=bound.step
    r['tv']=q.rms_lower;r['tv16']=stages[min(len(stages)-1,16)].step.rms_lower
    r['gap']=float(bound.upper-r['tv']);r['approx']=bound.upper
    w=Blocks(X,z,256).apply(2.)
    r['local']=w.rms_lower;r['time']=bound.iteration
    normsum=norm(z-clean)**2
    after=norm(q.output-clean)
    r['after']=after/math.sqrt(L)
    r['gain']=20*math.log10(R/r['after']) if R and r['after'] else 0.
    r['tvExcess']=max(0.,r['tv']-R,r['tv16']-R,r['local']-R,
        (q.energy-(normsum-after*after))/(1+normsum),(w.energy-(normsum-norm(w.output-clean)**2))/(1+normsum),
        (q.energy-q.gain_lower)/(1+normsum),r['tv']-bound.upper)
    if name in ('motion','random','shared','zero'):
        r['one']=float(single(u,y,m).min())
        r['trim']=trim(u,y,m,1,128)
        r['kExcess']=max(0.,r['one']-R,r['trim']-R)
    if name=='motion':
        search=list(levels(u,y,m,4,128,4))
        final=search[-1]
        assert final.profile.lower[1]-1.e-8<=r['one']<=final.profile.upper[1]+1.e-8
        for k in (2,3,4):
            r['k'+str(k)]=float(final.profile.lower[k])
            r['ub'+str(k)]=float(final.profile.upper[k])
            r['kExcess']=max(r['kExcess'],r['k'+str(k)]-R)
        r['need']=final.profile.necessary(.05)
        r['refined_fits']=final.fitted
    return r
def worker(job):
    seed,i,j=job
    b=subprocess.check_output(['node','track.mjs'],input=json.dumps(job).encode())
    data=np.frombuffer(b,dtype='<f8').reshape(j-i,-1)
    rows=[]
    for a in data:
        F=a[:32*n].reshape(4,8*n)
        additional=a[32*n:-32].reshape(5,4,n)
        prior=a[-32:].reshape(4,8)
        roots={name:block(item,name) for name,item in zip(names,[F[:,-n:],*additional])}
        roots['motion'].update(detect(F,prior))
        rows.append(roots)
    return rows
def summary(rows):
    panel={};rates={};numeric={}
    for name in names:
        a={k:np.array([r[name][k] for r in rows],float) for k in rows[0][name]}
        rates[name]={k:wilson(v>.05) for k,v in a.items() if k in ('tv','tv16','true','local','trim','one','fold','history','agnostic','k2','k3','k4','C4096','C1024','C512','C256')}
        panel[name]=cases(a)
        if name=='motion':
            numeric.update({'tv-minus-local':(a['tv']>.05)*1.-(a['local']>.05),
                'tv-minus-16':(a['tv']>.05)*1.-(a['tv16']>.05),
                'one-minus-trim':a['one']-a['trim']})
            for C in (4096,1024,512,256):numeric['agnostic-minus-'+str(C)]=(a['agnostic']>.05)*1.-(a['C'+str(C)]>.05)
    paired=cases(numeric)
    wrong=wilson([max(t['tvExcess'] for t in r.values())>1.e-8 or max(t.get('kExcess',0.) for t in r.values())>1.e-8 for r in rows])
    bad=wilson([r['motion']['overshoot']>1.e-8 for r in rows])
    a=rates['motion']
    scores={'general':a['agnostic']['mean'],'general_lo':a['agnostic']['low'],
        'general_diff_lo':min(v['low'] for k,v in paired.items() if k.startswith('agnostic')),
        'general_bad':bad['mean'],'tv':a['tv']['mean'],'tv_lo':a['tv']['low'],
        'tv_diff_lo':paired['tv-minus-local']['low'],'tv_bad':wrong['mean'],
        'one':a['one']['mean'],'k4':a['k4']['mean'],'action_db':panel['motion']['gain']['mean']}
    return dict(metrics=scores,panel=panel,rates=rates,paired=paired,wrong=wrong,agnostic_bad=bad)
if __name__=='__main__':
    id=sys.argv[1];rows=batches(id,worker)
    output(id,summary(rows),rows)
