"""Integrity and numerical checks. Re-compute all summary tables from per-seed counts."""
import csv,io,hashlib,subprocess,sys
from pathlib import Path
import numpy as np
from scipy.stats import beta
from study import generate
import adaptive, diskq, calibrate, proposed,streaming
def check_lock(path):
    for line in path.read_text().splitlines():
        digest,file=line.split()
        assert hashlib.sha256((path.parent/file).read_bytes()).hexdigest()==digest
for path in Path('.').rglob('*.sha256'):check_lock(path)
def verify_report(script,output):
    r=subprocess.check_output([sys.executable,script+'.py','stats']).decode()
    orig=Path(output+'.csv').read_text()
    for s,t in zip(r.splitlines(),orig.splitlines(),strict=True):
        for a,b in zip(s.split(','),t.split(','),strict=True):
            if a!=b:assert abs(float(a)-float(b))<1.e-11
if __name__=='__main__':
    seen=set()
    for script,log,report in [('study','blind','rates'),('verify54','n54','n54_result'),('verify53','n53','n53_result'),
                          ('calibrated_test','calibration','cal_rates'),('adaptive','adaptive','adaptive_rates'),('pair48','pair48','pair_rates')]:
        verify_report(script,report)
        for r in csv.DictReader(open(log+'.csv')):
            assert int(r.get('invalid',0))==int(r.get('unordered',0))==0
            if log!='pair48':
                s=int(r['seed']);assert s not in seen;seen.add(s)
    print('distinct estimator seeds',len(seen))
    rows=[r for r in csv.DictReader(open('rates.csv')) if r['case']=='200']
    assert len(rows)==23
    with open('joint.csv','w') as out:
        print('N,source,n,previous,hits,rate,lo,hi,status',file=out)
        def add(N,source,n,a,b,tail):
            lo=beta.ppf(tail,b,n-b+1);hi=beta.isf(tail,b+1,n-b)
            status='pass' if lo>=.99 else 'below' if hi<.99 else 'open'
            print(N,source,n,a/n,b,b/n,lo,hi,status,sep=',',file=out)
        for r in rows:add(int(r['N']),'scan',int(r['n']),int(r['prev_hits']),int(r['new_hits']),.02/(2*23))
        for k,alpha in [(53,.004),(54,.025)]:
            t=next(csv.DictReader(open(f'n{k}_result.csv')))
            add(k,'verify',int(t['n']),int(t['prev']),int(t['new']),alpha/2)
    rng=np.random.default_rng(901331)
    y,f,d=generate(rng,768,64,'200')
    a,n=adaptive.estimate(y)
    # Changing every observation after a stopping time must leave results unchanged.
    z=y.copy()
    mask=np.arange(64)[None]>=n[:,None]
    z[mask]=rng.standard_normal(mask.sum())+1j*rng.standard_normal(mask.sum())
    b,m=adaptive.estimate(z)
    assert np.array_equal(n,m) and np.array_equal(a,b)
    # Positive common scaling by a power of two leaves the blind estimates unchanged.
    direct=diskq.estimate(y[:,:48])
    check=diskq.estimate(y[:,:48]*4.)
    assert np.allclose(direct,check,rtol=0,atol=1.e-12)
    # NumPy complex reductions can round differently for different batch lengths.
    reference=diskq.estimate(y[::-1,:48])[::-1]
    assert np.array_equal(direct,reference)
    small=streaming.fixed(y[:,:48])
    one=np.concatenate([diskq.estimate(t[None,:48]) for t in y])
    np.testing.assert_allclose(one,small,atol=1.e-12,rtol=0)
    hits=lambda x:np.max(abs(x-f),axis=1)<d*.5
    print('batch vs one, max deviation in Hz',np.max(abs(one-direct))*1e8,'hit switches',np.sum(hits(one)!=hits(direct)))
    u,v=streaming.sequential(y)
    for j in range(64):
        x,L=streaming.sequential(y[j:j+1])
        assert v[j]==L[0]
        np.testing.assert_allclose(x[0],u[j],rtol=0,atol=1.e-12)
    verify_report('streaming','small_rates')
    print('prefix, individual, permutation, gain and small-block checks passed')
