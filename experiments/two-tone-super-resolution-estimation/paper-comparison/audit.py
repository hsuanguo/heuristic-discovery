"""Only NumPy required. No re-simulation. Validate the compressed ledger."""
from summarize import D,rows
import numpy as np
from collections import defaultdict
import hashlib
with np.load(D/'hits.npz') as a:
    for name,size in [('main',113),('rim',32),('fine',8),('repeat',18),('near',132),('confirm',18)]:
        rset=rows(name)
        checked=defaultdict(dict)
        for r in rset:
            k=r['id'] if 'id' in r else 'confirm_%s_%s_%s'%(r['angle'],r['beta'],r['seed'])
            p=np.unpackbits(a[k+'_'+r['method']]).astype(bool)
            assert len(p)==int(r['n']) and sum(~p)==int(r['misses'])
            checked[k][r['method']]=p
        assert len(checked)==size
        for r in rset:
            k=r['id'] if 'id' in r else 'confirm_%s_%s_%s'%(r['angle'],r['beta'],r['seed'])
            p=checked[k]
            v=p[r['method']]
            if name=='confirm':o=p['NoBalance'];wc,lc='new_only','control_only'
            else:o=p['SoftBox'];wc,lc='softbox_only','baseline_only'
            assert int((o&~v).sum())==int(r[wc]) and int((~o&v).sum())==int(r[lc])
        print(name,len(checked),'cells verified')
for k in ('0_50_1050_disk_288_0','confirm_72_10_80800120'):
    with np.load(D/('sample_'+k+'.npz')) as a:
        h=hashlib.sha256(a['iq'].astype('<c16').tobytes()).hexdigest()
        assert any(r['sha256']==h for r in rows('confirm' if k.startswith('confirm') else 'main'))
print('Both example IQ digests verified')
