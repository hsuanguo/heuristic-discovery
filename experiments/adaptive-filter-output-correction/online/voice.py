"""Exposed room/speaker panel. Simulated probes and mixtures, no microphone recording."""
from study import *
from closed import tube2,sw
from arena import seedseq
from radius_dev import ar
from switches import single
import numpy as np
import wave,io,math
CACHE=Path(os.environ.get('CERT_AUDIO',str(HERE.parents[2]/'runs'/'echo-lms-data')))
REF=read(HERE.parent/'round3/results/sources.json')
M,L=32,4096
def signal(name):
    b=(CACHE/name).read_bytes()
    assert hashlib.sha256(b).hexdigest()==REF['files'][name]['sha256']
    with wave.open(io.BytesIO(b),'rb') as w:
        assert w.getsampwidth()==2
        return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels())[:,0].astype(float)
def unit(a):return a/np.linalg.norm(a)
def rms(a):return float(np.sqrt(np.mean(a*a)))
def standard(a):return a/rms(a)
def response(label):
    raw=signal('air_type1_air_binaural_'+label+'.wav')
    fir=.5*np.sinc(.5*np.arange(-31,32))*np.hamming(63)
    y=np.convolve(raw,fir/fir.sum(),'same')[::2]
    k=max(int(np.argmax(abs(y)))-8,0)
    return unit(y[k:k+M]),unit(y[k:k+2048])
def calibration(seed,room,h):
    n=16384
    u=ar(seedseq(seed,room,'u'),n,.2)
    v=ar(seedseq(seed,room,'v'),n,.45)*.08
    d=v+np.convolve(u,h)[:n]
    q=tube2(u,d,M,.05/6)
    assert q is not None and np.isfinite(q.radius)
    ok=np.linalg.norm(q.Q.T@v[M-1:])<=q.radius+1.e-8
    return dict(center=q.estimate.tolist(),inv=q.inv.ravel().tolist(),radius=q.radius),int(ok)
def rerun(u,d,center):
    # Independent matched reconstruction of the baseline's outputs for the one-switch test.
    w=np.array(center);x=np.zeros(M);out=np.zeros(L)
    for i,s in enumerate(u):
        x[1:]=x[:-1];x[0]=s
        out[i]=w@x
        w+=.35*x*((d[i]-out[i])/(.01+x@x))
    return out
def panel(seed):
    speakers=sorted({k.split('_')[1] for k in REF['files'] if k.startswith('0_')})
    assert len(speakers)==6
    voice=[standard(np.concatenate([signal(f'{j}_{s}_1.wav') for j in range(10)])[:24576]) for s in speakers]
    rows=[];request=[]
    for room,(r1,r2) in REF['pairs'].items():
        h,full=response(r1);h2,_=response(r2)
        opt,ok=calibration(seed,room,h)
        for i,name in enumerate(speakers):
            u=voice[i][10240:14336]
            v=.03*seedseq(seed,room,name).normal(size=L)
            v[L//2:]+=standard(voice[(i+1)%6][11264:13312])
            a,b,c=[np.convolve(u,z)[:L] for z in (h,h2,full)]
            b[:L//2]=a[:L//2]
            request.append(dict(opt=opt,u=u.tolist(),v=v.tolist(),a=a.tolist(),b=b.tolist(),c=c.tolist()))
            item={'room':room,'speaker':name,'ok':ok,'jump_size':float(np.linalg.norm(h2-h))}
            for t,f in [('fixed',a),('jump',b),('tail',c)]:
                y=rerun(u,f+v,opt['center'])
                z=float(single(u,y,M).min())
                item[t]={'bound':z,'rms':rms((y-f)[M-1:]),'all':rms(y-f)}
            rows.append(item)
    res=json.loads(subprocess.check_output(['node','voice.mjs'],input=json.dumps(request).encode()))
    assert len(rows)==len(res)==36
    for a,b in zip(rows,res):
        for name,val in b.items():
            if name=='declared':a[name]=a['jump'].copy()
            assert abs(math.sqrt(val['mse'][0])-a[name]['all'])<1.e-8
            a[name].update(val)
    return rows
def summary(rows):
    ans={}
    for name in ('fixed','jump','declared','tail'):
        rr=[r[name] for r in rows]
        z=np.array([r['mse'] for r in rr])
        hist=10*np.log10(z[:,0:1]/z)
        mean=np.mean(hist,0)
        d=dict(zip(('base','clip','center','mix','guard','cap','weak'),map(float,mean)))
        if name=='declared':del d['weak']
        d.update(worse=sum(int(r['lost'][4]>1.e-8) for r in rr),
                 negative=int(np.sum(hist[:,4]<-1.e-8)),maximum=max(r['limit'] for r in rr),
                 extra=max(r['model'] for r in rr),bad=sum(max(r['proof'],r['error'])>1.e-8 for r in rr),
                 single=sum(r['bound']>.05 for r in rr),large=sum(r['rms']>.05 for r in rr),
                 overshoot=sum(r['bound']>r['rms']+1.e-8 for r in rr),
                 typical=float(np.median([r['bound'] for r in rr])),rms=float(np.median([r['rms'] for r in rr])),
                 hits=sum(r['bound']>.05 and r['rms']>.05 for r in rr),
                 caps=float(np.max(np.sqrt(z[:,5])-np.sqrt(z[:,0]))))
        ans[name]=d
    metrics=dict(calibrations=sum(t['ok'] for t in rows[::6]),cases=len(rows),gain=ans['fixed']['guard'],
           misses=ans['fixed']['bad']+ans['declared']['bad'],false=ans['fixed']['overshoot']+ans['jump']['overshoot'],
           largest=max(d['maximum'] for d in ans.values()),anchor=max(d['extra'] for d in ans.values()),
           tailFailures=ans['tail']['worse'],jumpFailures=ans['jump']['worse'])
    return dict(metrics=metrics,cases=ans)
if __name__=='__main__':
    ident=sys.argv[1];rows=panel(read(D/(ident+'.seed.json'))['seed'])
    output(ident,summary(rows),rows)
