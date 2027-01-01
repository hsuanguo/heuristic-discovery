"""Accounting only. Save an overwritten statistic without changing any underlying trial."""
from study import *
import voice
def reconcile():
    upstream.freeze.verify(upstream.ECHO,upstream.manifest('voice'))
    packed=D/'voice.jsonl.gz'
    old=[json.loads(s) for s in gzip.decompress(packed.read_bytes()).splitlines()]
    original=read(D/'voice.json')
    values=[]
    call=voice.single
    def recorded(*a,**kw):
        z=call(*a,**kw)
        values.append(float(z.min()))
        return z
    voice.single=recorded
    try:rows=voice.panel(read(D/'voice.seed.json')['seed'])
    finally:voice.single=call
    assert rows==old and voice.summary(rows)==original and len(values)==108
    dat=[]
    for i,r in enumerate(rows):
        s=dict(zip(('fixed','jump','tail'),values[3*i:3*i+3]))
        s['declared']=s['jump']
        for name,value in s.items():
            if name!='tail':assert value<=r[name]['rms']+1.e-8
            r[name]['bound']=value
        dat.append(dict(room=r['room'],speaker=r['speaker'],one_change=s))
    a=voice.summary(rows)
    for k,v in a['metrics'].items():
        if k!='false':assert v==original['metrics'][k]
    for name,row in a['cases'].items():
        for k,v in row.items():
            if k not in ('single','hits','typical','overshoot'):assert v==original['cases'][name][k]
    assert a['metrics']['false']==0
    a.update(restore=dat,origin=hashlib.sha256(packed.read_bytes()).hexdigest(),
        audit=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    file=D/'voice.accounting.json'
    if not file.exists():save(file,a)
    assert read(file)==a
    print('All 36 rows identical. Corrected name collision, K=1 only.',a['metrics'])
if __name__=='__main__':reconcile()
