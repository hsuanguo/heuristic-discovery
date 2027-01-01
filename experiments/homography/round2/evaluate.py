"""Frozen HPatches evaluation: labels loaded only here; algorithms get matches."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
os.environ.setdefault("OMP_NUM_THREADS","1")
import cv2,numpy as np,sys,json,zipfile,io,time,argparse,hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from prepare_hpatches import ROOT,ZIP,CACHE,PREFIX
sys.path.insert(0,str(ROOT.parent/'lab'))
import benchmark as b,extended
from candidate import apply
from adaptive import estimate
from eiv import estimate as estimate_eiv
from candidate import estimate as previous
cv2.setNumThreads(1)

def score(H,truth,corners):
    if H is None or not np.isfinite(H).all():return 1000.
    e=np.mean(np.linalg.norm(apply(H,corners)-apply(truth,corners),axis=1))
    return float(min(e,1000.)) if np.isfinite(e) else 1000.

def process(task):
    scene,files,configs=task
    cv2.setNumThreads(1)
    rows=[]
    with zipfile.ZipFile(ZIP) as z:
        for rel,n in files:
            path=ROOT/rel
            i=int(path.stem.rsplit('_',1)[1])
            with np.load(path) as d:
                a=d['a'];c=d['b'];q=d['q'];h,w=d['shape']
            gt=np.loadtxt(io.BytesIO(z.read(f"{PREFIX}{scene}/H_1_{i}")))
            corners=np.array([[0,0],[w-1,0],[w-1,h-1],[0,h-1]],float)
            for cfg in configs:
                start=time.perf_counter();kind='baseline'
                try:
                    if len(a)<4:H=None;kind='too_few_matches'
                    elif cfg['mode']=='adaptive':H,kind=estimate(a,c,q,713,return_meta=True,**cfg['params'])
                    elif cfg["mode"]=="eiv":H,kind=estimate_eiv(a,c,q,713,return_meta=True,**cfg["params"])
                    elif cfg['mode']=='previous':H=previous(a,c,q,713,variant='graph-only',scale=10);kind='projective'
                    else:H=b.baseline(a,c,q,713,cfg['mode'],cfg['t'])
                except Exception as exc:H=None;kind='failed:'+type(exc).__name__
                ms=(time.perf_counter()-start)*1000
                rows.append({'method':cfg['name'],'scene':scene,'pair':i,'corner_error':score(H,gt,corners),'ms':ms,'matches':len(a),'kind':kind})
    return scene,rows

def stats(rows):
    e=np.array([r['corner_error'] for r in rows])
    if not len(e):return {}
    return {'pairs':len(e),'scenes':len(set(r['scene'] for r in rows)),
            **{f'auc@{t}':float(np.maximum(1-e/t,0).mean()) for t in (1,3,5)},
            **{f'acc@{t}':float((e<t).mean()) for t in (1,3,5)},
            'median_corner':float(np.median(e)),'mean_capped_corner':float(e.mean()),
            'median_ms':float(np.median([r['ms'] for r in rows])),
            'kind_counts':{k:sum(r['kind']==k for r in rows) for k in sorted(set(r['kind'] for r in rows))}}
def summarize(rows,configs):
    out={}
    for c in configs:
        rr=[r for r in rows if r['method']==c['name']]
        out[c['name']]={'all':stats(rr),'illumination':stats([r for r in rr if r['scene'].startswith('i_')]),'viewpoint':stats([r for r in rr if r['scene'].startswith('v_')])}
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--configs',type=Path,required=True)
    p.add_argument('--workers',type=int,default=4);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    configs=json.loads(args.configs.read_text())
    m=json.loads((ROOT/'results/match_manifest.json').read_text())
    # Dataset checksum was obtained before matching; compare recorded manifest.
    expected=(ROOT/'dataset.sha256').read_text().split()[0]
    assert m['zip_sha256']==expected
    tasks=[(s,f,configs) for s,f in sorted(m['scenes'].items())];rows=[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for s,rr in pool.map(process,tasks):
            rows.extend(rr);print("completed",s,len(rows),flush=True)
    result={'protocol':'fixed RootSIFT correspondence, local HPatches corner AUC','configs':configs,'pairs_per_method':m['pairs'],'results':summarize(rows,configs),'rows':rows}
    args.out.write_text(json.dumps(result,indent=2))
    for method,stat in result['results'].items():print(method,stat['all'],flush=True)
if __name__=='__main__':main()
