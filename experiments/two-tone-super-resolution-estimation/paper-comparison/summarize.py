from pathlib import Path
import csv,collections
import numpy as np
D=Path('out')
def rows(name):return list(csv.DictReader(open(D/(name+'.csv'))))
def boundary(name):
    grouped=collections.defaultdict(list)
    for r in rows(name):grouped[int(r['angle']),float(r['sigma']),r['method']].append(r)
    out={}
    for (a,s,m),v in grouped.items():
        v.sort(key=lambda x:float(x['gap']))
        first=1+max([i for i,r in enumerate(v) if int(r['misses'])]+[-1])
        value=float(v[first]['gap']) if first<len(v) else np.nan
        out.setdefault((a,s),{})[m]=(value,first==0)
    return out
def overview():
    with open(D/'transitions.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('law angle sigma UE UE5 ML SoftBox Soft_native better_external delta_vs_better relative_percent'.split())
        for name in ['main','rim']:
            if not (D/(name+'.csv')).exists():continue
            for key,v in boundary(name).items():
                a=[v.get(k,(np.nan,False))[0] for k in ['UE','UE5','ML','SoftBox','Soft']]
                best=min(a[0],a[2])
                row=[name,*key,*a,best,round(a[3]-best,4),round(100*(a[3]/best-1),3)]
                assert not any(x[1] for x in v.values()),(key,v)
                print(row);w.writerow(row)
    if not (D/'confirm.csv').exists():return
    def agg(name):
        summary=collections.defaultdict(dict)
        for r in rows(name):
            z=summary[int(r['angle']),float(r['gap']),int(r['beta'])]
            k=r['method']
            z[k]=z.get(k,0)+int(r['misses'])
        return summary
    for name in ['holdout','confirm']:
        for key,v in agg(name).items():print(name,*key,*v.values())
if __name__=='__main__':overview()
