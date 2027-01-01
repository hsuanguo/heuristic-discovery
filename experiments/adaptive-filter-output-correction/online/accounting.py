"""Post-lock descriptive arithmetic from existing observations only. No new simulations or selection."""
from study import *
from paired import wilson,cases
import numpy as np
def data(name):
    return [json.loads(line) for line in gzip.decompress((D/(name+'.jsonl.gz')).read_bytes()).splitlines()]
def account():
    dyn,pref=data('dynamic'),data('prefix-final')
    assert len(pref)==len(dyn)==512
    d=read(D/'dynamic.json');p=read(D/'prefix-final.json')
    panels={}
    for k in dyn[0]:
        s=[v[k] for v in dyn]
        lo=np.array([t['tv'] for t in s]);hi=np.array([t['approx'] for t in s]);r=np.array([t['true'] for t in s])
        assert (lo<=hi+1e-8).all() and (lo<=r+1e-8).all()
        yes=lo>.05;no=hi<=.05;uncertain=(~yes)&(~no)
        assert not (yes&no).any()
        panels[k]=dict(trigger=wilson(yes),possible=wilson(~no),blocked=wilson(no),gap=wilson(uncertain))
        assert panels[k]['trigger']==d['rates'][k]['tv']
        if k!='zero':
            panels[k].update(cases({'lowerRatio':lo/r,'upperRatio':hi/r}))
    active={}
    for k in pref[0]['full']:
        rows=[v['full'][k] for v in pref]
        M=np.array([r['mse'] for r in rows])
        amounts=cases({'saving':[r['saving'] for r in rows],
                       'actual':M[:,0]-M[:,4],'spend':[r['effort'] for r in rows],
                       'share':[r['bound'] for r in rows]/np.sqrt(M[:,0]),
                       'safe_vs_mix':10*np.log10(M[:,3]/M[:,4])})
        for i,alg in enumerate(['base','clip','center','mix','guard','cap','weak']):
            amounts['negative_'+alg]=wilson(M[:,i]>M[:,0]+1e-10)
        amounts['ever']=wilson([r['alarm'] for r in rows])
        amounts['always']=wilson([r['lost'][4]<=1e-8 for r in rows])
        active[k]=amounts
        if k!='surprise':
            assert all(r['saving']>=r['effort']-1e-10 for r in rows)
            assert max(r['saving']-r['mse'][0]+r['mse'][4] for r in rows)<=1e-8
    rate=p['rates']
    assert rate['bad']['count']==0 and d['wrong']['count']==0
    lines=[json.loads(s) for s in upstream.EVENTS.read_text('utf8').splitlines()]
    done=[s for s in lines if s['status']!='planned']
    assert len(done)==26
    costs={'total':sum(s['cost']['seconds'] for s in done),
           'holdouts':sum(s['cost']['seconds'] for s in done if s['trial_id'] in ('dynamic','prefix-final')),
           'failures':[s['trial_id'] for s in done if s['status']=='failed']}
    return dict(note='Descriptive reaggregation of locked records only. The upper bound concerns distance to the TV class.',
           TV=panels,post=active,trialCosts=costs)
if __name__=='__main__':
    v=account()
    out=D/'accounting.json'
    if not out.exists():save(out,v)
    assert v==read(out)
    print(v['trialCosts'])
    print('Groups ruled out by a feasible path', {k:r['blocked']['count'] for k,r in v['TV'].items()})
    print(v['post']['ordinary'])
