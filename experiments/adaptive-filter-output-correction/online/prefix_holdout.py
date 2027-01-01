"""One calibration per independent group. All label-free comparisons share its coverage event."""
from paired import *
from arena import cal,seedseq,simulate
from challenge import sim
from queries import Queries
from closed import tube2,sw
from integer import enclose,IntGuard
from radius_dev import unit,ar
def norm(x):return float(np.linalg.norm(x))
def checkrow(row,obj,x,v,d,index,seed):
    h=np.array(row['truth']);m=len(h);n=len(x)
    g=seedseq(seed,index,'postselection')
    L=n-m+1;X=sw(x,m)[:,::-1].copy()
    truth=X@h
    # Every choice after this point is permitted by the same one-calibration event.
    w=obj.estimate
    center=X@w
    ans=Queries.from_region(obj)
    dc=norm(obj.Q.T@v[m-1:])
    score={'in':int(dc<=obj.radius+1.e-8),'actual':norm(truth-center)/math.sqrt(L),
           'root':obj.radius/math.sqrt(L),'simple':obj.diagnostics[1]/math.sqrt(L),
           'tri':obj.diagnostics[2]/math.sqrt(L),'rho':list(obj.rho)}
    assert np.isfinite(list(score.values())[:-1]).all()
    candidates=[w+.15*unit(g,m) for k in range(24)]
    other=max(candidates,key=lambda a:norm(X@(a-w)))
    near_est=obj.frozen(w)
    far_est=obj.frozen(other)
    matched=obj.live(center)
    miss=max(0.,dc-obj.radius,score['actual']-matched[1],matched[0]-score['actual'])
    for t in (w,other):
        a,b=obj.frozen(t)
        miss=max(miss,norm(t-h)-b,a-norm(t-h))
    score['ok']=int(matched[1]<=.05);score['large']=int(far_est[0]>.05)
    score['coef']=near_est[1]
    # Choose any post-calibration reference and a difficult subset from the predictions themselves.
    zz=ar(g,1500+m-1,-.75)
    F=sw(zz,m)[:,::-1].copy()
    prediction=F@other
    fast=F@w
    clean=F@h
    select=np.argsort(abs(prediction-fast))[-256:]
    contrast=[]
    for ids in (np.arange(1500),np.arange(55,886),select):
        for y in (prediction,fast):
            lo,hi=ans.rms(F[ids],y[ids])
            t=norm(y[ids]-clean[ids])/math.sqrt(len(ids))
            miss=max(miss,lo-t,t-hi)
        lo,hi=ans.difference(F[ids],prediction[ids],fast[ids])
        value=float(np.mean((prediction[ids]-clean[ids])**2-(fast[ids]-clean[ids])**2))
        miss=max(miss,lo-value,value-hi)
        contrast.append(lo)
    score['rank']=int(min(contrast)>0);score['miss']=miss
    # Deliberate model break. The source probe has an extra .30*u_t component in the interference.
    # Equivalent to an additional direct physical tap under the clean calibration model.
    linked=d+.30*x
    bad=tube2(x,linked,m,.05)
    score['linkMiss']=int(bad is not None and norm(bad.Q.T@(linked[m-1:]-truth))>bad.radius+1.e-8)
    return score
def counts(seed,g,row,reg):
    m=32;n=1024
    Z=seedseq(seed,g,'adc');E=seedseq(seed,g,'adc-noise')
    h=np.array(row['truth']);r=sum(reg.rho)/2
    u=ar(Z,n,.25);v=.15*ar(E,n,.45)
    shape=enclose(reg.estimate,reg.inv,reg.radius,r)
    results={}
    for bits in (8,12,16):
        scale=1<<(bits-4)
        x=np.zeros(m,dtype=np.int64);w=reg.estimate.copy()
        q=IntGuard(shape,bits)
        loss=base=0.;gap=0.;moved=peak=clips=0
        for t in range(n):
            x[1:]=x[:-1];x[0]=max(q.lo,min(q.hi,round(u[t]*scale)))
            f=float(h@x);b=float(w@x);d=f+v[t]*scale
            w=w+.35*x*((d-b)/(.01*scale**2+x@x))
            pred=max(q.lo,min(q.hi,round(b)));clips+=int(pred!=round(b))
            z=q.step(x[0],pred)
            base+=(pred-f)**2;loss+=(z-f)**2;moved+=int(z!=pred)
            gap=max(gap,(loss+q.E-base)/(scale*scale))
            peak=max(peak,(q.H**2<<(2*shape.P)).bit_length(),(shape.k*shape.k*q.T).bit_length())
        results[str(bits)]={'gain':10*math.log10(base/loss),'rate':moved/n,'bad':int(gap>1.e-8),'width':peak,'saturation':clips}
    return results
def worker(job):
    seed,start,end=job
    inps=[];rows=[]
    for g in range(start,end):
        row,q,u,v,d=cal(seed,g)
        row['keep']=g==0
        check=checkrow(row,q,u,v,d,g,seed)
        inps.append(row)
        rows.append({'test':check,'integer':counts(seed,g,row,q) if g<128 else None})
    # The supplementary suite must include the reported bound on every prefix.
    import subprocess
    alt=json.loads(subprocess.check_output(['node','competition.mjs'],input=json.dumps(inps).encode()))
    comp=sim(inps)
    for a,h,b in zip(rows,alt,comp):
        a['full']=b
        a['extra']=h
        # A single simultaneous assertion per independent unit.
        t=a['test']
        a['bad']=bool(t['miss']>1.e-8 or not t['in']
            or any(max(z['proof'],z['error'])>1.e-8 for k,z in b.items() if k!='surprise')
            or any(max(z['wrongBound'],z['miss'])>1.e-8 for k,z in h.items() if k!='bad')
            or (a['integer'] and any(z['bad'] for z in a['integer'].values())))
    return rows
def summarize(rows):
    panel={};binary={}
    test={k:[r['test'][k] for r in rows] for k in rows[0]['test'] if k!='rho'}
    batch=cases(test)
    for name in ('ok','large','rank','linkMiss','in'):binary[name]=wilson(test[name])
    binary['bad']=wilson([r['bad'] for r in rows])
    limits=[];oracle=[];powers={}
    for table in ('full','extra'):
        labels=['base','clip','center','mix','guard','cap','weak'] if table=='full' else ['base','clip','guard','center','hostile']
        index=labels.index('guard')
        for k in rows[0][table]:
            name=table+'.'+k
            a=[r[table][k] for r in rows]
            M=np.stack([t['mse'] for t in a])
            assert np.min(M)>0
            series={'base_mse':M[:,0],'new_mse':M[:,index],'base_rms':np.sqrt(M[:,0]),'new_rms':np.sqrt(M[:,index])}
            for j,label in enumerate(labels[1:],1):
                if label=='weak' and k in ('small','declared','varying'):continue
                series[label]=10*np.log10(M[:,0]/M[:,j])
            series['vs_clip']=10*np.log10(M[:,1]/M[:,index])
            series['vs_center']=10*np.log10(M[:,labels.index('center')]/M[:,index])
            series.update({z:[t[z] for t in a] for z in ('rate','extra','worse')})
            if table=='full':
                series['cap_excess']=np.sqrt(M[:,5])-np.sqrt(M[:,0])
                series['bound']=[t['bound'] for t in a]
                series['effort']=[t['effort'] for t in a]
                limits+= [t['limit'] for t in a];oracle+=[t['model'] for t in a]
                flags={label:wilson([t['lost'][j]>1.e-8 for t in a]) for j,label in enumerate(labels) if j and not (label=='weak' and k in ('small','declared','varying'))}
                flags['positive']=wilson([t['bound']>.05 for t in a])
                flags['exceed']=wilson(np.sqrt(M[:,0])>.05)
            else:
                flags={'guard':wilson([t['loss']>1.e-8 for t in a]),'center':wilson([t['instant'] for t in a])}
            powers[name]=flags
            panel[name]=cases(series)
    adc={}
    subset=[r['integer'] for r in rows if r['integer'] is not None]
    for s in ('8','12','16'):
        values=[t[s] for t in subset]
        adc[s]=dict(avg=cases({z:[v[z] for v in values] for z in ('gain','rate','saturation')}),
            bad=wilson([v['bad'] for v in values]),bits=max(v['width'] for v in values))
    p=panel['full.ordinary']
    metrics=dict(bad=binary['bad']['mean'],gain=p['guard']['mean'],gain_lcb=p['guard']['low'],clip_lcb=p['vs_clip']['low'],
         cap_lcb=p['cap']['low'],maximum=max(limits),oracle=max(oracle),quiet=panel['full.quiet']['guard']['mean'],
         failure=powers['full.surprise']['guard']['mean'],report_hit=powers['full.ordinary']['positive']['mean'])
    return dict(metrics=metrics,panel=panel,calibration=batch,rates=binary,occurrence=powers,adc=adc)
if __name__=='__main__':
    id=sys.argv[1];rows=batches(id,worker)
    output(id,summarize(rows),rows)
