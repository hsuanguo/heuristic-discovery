"""SupeRANSAC 1.0 adapter for Python 3.11 (published wheel ABI)."""
import os
os.environ.setdefault("OMP_NUM_THREADS","1")
os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
import pysuperansac as p,numpy as np,json,zipfile,io,re,time,argparse
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
ROOT=Path(__file__).resolve().parent;ZIP=ROOT/'hpatches-sequences-release.zip';PREFIX='hpatches-sequences-release/'
def estimate(a,b,shape1,shape2,t):
    if len(a)<4:return None,0
    cfg=p.RANSACSettings();cfg.min_iterations=100;cfg.max_iterations=20000
    cfg.inlier_threshold=float(t);cfg.confidence=.999;cfg.scoring=p.ScoringType.MAGSAC
    cfg.sampler=p.SamplerType.PROSAC;cfg.local_optimization=p.LocalOptimizationType.GCRANSAC;cfg.final_optimization=p.LocalOptimizationType.LSQ
    H,inliers,score,iterations=p.estimateHomography(np.ascontiguousarray(np.c_[a,b]),[float(shape1[1]),float(shape1[0]),float(shape2[1]),float(shape2[0])],config=cfg)
    if H is None or len(inliers)<4:return None,iterations
    return H,iterations
def project(H,a):
    v=a@H[:,:2].T+H[:,2]
    with np.errstate(divide='ignore',invalid='ignore'):return v[:,:2]/v[:,2,None]
def error(H,a,b,rmse=False):
    if H is None or not np.isfinite(H).all():return 1000.
    e=np.linalg.norm(project(H,a)-b,axis=1);v=np.sqrt(np.mean(e**2)) if rmse else np.mean(e)
    return float(min(v,1000)) if np.isfinite(v) else 1000.
def ppm_shape(z,member):
    with z.open(member) as f:header=f.read(1024)
    # PPM header's first tokens: magic, width, height, maxval. Strip comments on header only.
    m=re.match(rb'P[56]\s+(?:#[^\n]*\n\s*)*(\d+)\s+(?:#[^\n]*\n\s*)*(\d+)\s+',header)
    if m is None:raise ValueError('PPM header not recognized')
    w,h=map(int,m.groups());return h,w
def dev():
    out={}
    cases=list(sorted((ROOT/'super_dev').glob('*.npz')))
    for t in [3,5,8,12]:
        rows=[]
        for f in cases:
            with np.load(f) as d:
                a,b,ga,gb=d['a'],d['b'],d['ga'],d['gb'];shape1=d['shape1'];shape2=d['shape2']
            for seed in [713,784]: # API has no exposed RNG seed; two repeats only.
                tic=time.perf_counter()
                try:H,it=estimate(a,b,shape1,shape2,t)
                except Exception:H=None;it=0
                rows.append({'scene':f.stem,'seed':seed,'rmse':error(H,ga,gb,True),'ms':(time.perf_counter()-tic)*1000,'iterations':int(it)})
        out[str(t)]={'rows':rows,'mean_log1p':float(np.mean(np.log1p([r['rmse'] for r in rows])))}
        print(t,out[str(t)]['mean_log1p'],flush=True)
        (ROOT/'results'/'super_dev.json').write_text(json.dumps(out,indent=2))
def scene_eval(task):
    scene,files,threshold=task;rows=[]
    with zipfile.ZipFile(ZIP) as z:
        for rel,n in files:
            path=ROOT/rel;i=int(path.stem.rsplit('_',1)[1])
            with np.load(path) as d:a,b,shape=d['a'],d['b'],d['shape']
            h,w=shape;shape2=ppm_shape(z,f'{PREFIX}{scene}/{i}.ppm')
            truth=np.loadtxt(io.BytesIO(z.read(f'{PREFIX}{scene}/H_1_{i}')))
            corners=np.array([[0,0],[w-1,0],[w-1,h-1],[0,h-1]],float)
            start=time.perf_counter()
            try:H,it=estimate(a,b,shape,shape2,threshold);kind='baseline'
            except Exception as exc:H=None;it=0;kind='failed:'+type(exc).__name__
            rows.append({'method':'SupeRANSAC','scene':scene,'pair':i,'corner_error':error(H,corners,project(truth,corners)),'ms':(time.perf_counter()-start)*1000,'matches':len(a),'iterations':int(it),'kind':kind})
    return scene,rows
def main():
    p=argparse.ArgumentParser();p.add_argument('--dev',action='store_true');p.add_argument('--threshold',type=float);p.add_argument('--workers',type=int,default=3)
    args=p.parse_args()
    if args.dev:return dev()
    if args.threshold is None:p.error('frozen threshold required')
    m=json.loads((ROOT/'results'/'match_manifest.json').read_text())
    rows=[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
      for s,rr in pool.map(scene_eval,[(s,f,args.threshold) for s,f in sorted(m['scenes'].items())]):
        rows.extend(rr);print(s,len(rows),flush=True)
    (ROOT/'results'/'super_hpatches.json').write_text(json.dumps({'threshold':args.threshold,'rows':rows},indent=2))
if __name__=='__main__':main()
