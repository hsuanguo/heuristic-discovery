"""Check every IQ digest and per-record score. Pack all hit vectors for sharing."""
import csv,hashlib
from collections import defaultdict
from summarize import rows,boundary,D
from experiment import draw
from robustness import randomcase
import numpy as np
def collapse():
    reps=rows('repeat')+rows('near')
    out=[]
    with open(D/'retest.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow('angle sigma start end method batch1 batch2 batch3 misses_at_primary_SoftBox_30k batches_pass_at_primary_SoftBox'.split())
        for (a,s),v in boundary('main').items():
            locked=v['SoftBox'][0]
            for m in ['UE','UE5','ML','SoftBox']:
                points=[r for r in reps if int(r['angle'])==a and float(r['sigma'])==s and r['method']==m]
                d=sorted(set(float(r['gap']) for r in points))
                assert len(points)==3*len(d)
                cuts=[]
                for j in '123':
                    vj=[int(r['misses']) for r in sorted(points,key=lambda z:float(z['gap'])) if r['rep']==j]
                    k=1+max([i for i,x in enumerate(vj) if x]+[-1])
                    cuts.append(('≤' if k==0 else '')+str(d[k]) if k<len(d) else '>'+str(d[-1]))
                misses=[int(r['misses']) for r in points if float(r['gap'])==locked]
                row=[a,s,d[0],d[-1],m,*cuts,sum(misses),misses.count(0)]
                w.writerow(row);print(*row)
def pack():
    bits={}
    for name in ['main','rim','fine','repeat','near','confirm']:
        data=defaultdict(list)
        for r in rows(name):
            key=r['id'] if 'id' in r else 'confirm_%s_%s_%s'%(r['angle'],r['beta'],r['seed'])
            data[key].append(r)
        for k,group in data.items():
            r=group[0];d=float(r['gap'])
            if name=='confirm':y,loc=randomcase(int(r['angle']),.01,d,int(r['beta']),int(r['seed']))
            else:y,loc,_=draw(int(r['angle']),round(1000*float(r['sigma'])),round(1000*d),int(r['rep']),r['law'])
            h=hashlib.sha256(y.astype('<c16').tobytes()).hexdigest()
            with np.load(D/(k+'.npz')) as a:
                assert np.array_equal(a['truth'],loc)
                for r in group:
                    m=r['method'];assert r['sha256']==h,(name,k,m)
                    z=np.sort(a[m],axis=1)
                    v=abs(z-loc).max(1)<d/2
                    assert int((~v).sum())==int(r['misses']),(name,k,m)
                    bits[k+'_'+m]=np.packbits(v)
                if k in ['0_50_1050_disk_288_0','confirm_72_10_80800120']:
                    np.savez_compressed(D/('sample_'+k+'.npz'),iq=y,**{k0:a[k0] for k0 in a})
        print(name,len(data),'verified')
    np.savez_compressed(D/'hits.npz',**bits)
if __name__=='__main__':
    collapse();pack()
