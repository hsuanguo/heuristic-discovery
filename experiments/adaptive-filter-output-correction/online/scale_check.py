"""After-the-fact triangle-inequality envelope of the midpoint, using only archived scalar MSEs.
Does not simulate a new strategy or read unrecorded predictions. No candidate selection.
"""
from study import *
import math
def compute():
    file=D/'prefix-final.jsonl.gz'
    records=[json.loads(line)['full']['ordinary']['mse'] for line in gzip.decompress(file.read_bytes()).splitlines()]
    lo=[];hi=[];diff=[]
    for row in records:
        base,guard,weak=(math.sqrt(row[i]) for i in (0,4,6))
        assert 0<weak<base and guard>0
        lo.append(20*math.log10(2*base/(base+weak)))
        hi.append(20*math.log10(2*base/(base-weak)))
        diff.append(20*math.log10((base-weak)/(2*guard)))
    assert len(records)==512 and min(diff)>0
    return dict(n=len(records),lower=math.fsum(lo)/len(lo),upper=math.fsum(hi)/len(hi),
                mean_advantage_at_least=math.fsum(diff)/len(diff),smallest_advantage_at_least=min(diff),
                origin=hashlib.sha256(file.read_bytes()).hexdigest(),
                scope='After-the-fact norm envelopes, not confidence intervals or a newly measured candidate.')
if __name__=='__main__':
    dest=D/'midpoint.json';a=compute()
    if not dest.exists():save(dest,a)
    assert read(dest)==a
    print(a)
