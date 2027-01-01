from pathlib import Path
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
os.environ.setdefault("OMP_NUM_THREADS","1")
import argparse, json, time, math
import cv2, numpy as np
from scipy.io import loadmat
cv2.setNumThreads(1)
ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get("HOMOGRAPHY_DATA",ROOT.parent/"magsac-reference/data/homography"))
BUDGET=20000
THRESHOLDS=(1,2,3,5,8,12)
MODES={"RANSAC":cv2.RANSAC,"USAC_DEFAULT":cv2.USAC_DEFAULT,"USAC_MAGSAC":cv2.USAC_MAGSAC,"USAC_PROSAC":cv2.USAC_PROSAC,"USAC_ACCURATE":cv2.USAC_ACCURATE,"USAC_FAST":cv2.USAC_FAST}
EVD_DEV=("cafe","cat","dum","face","fox")
EVD_TEST=("girl","grand","index","mag","pkk","shop","there","vin")

def dataset(split):
    if split=="dev":
        for path in sorted(DATA.glob("*_pts.txt")):
            name=path.stem[:-4]
            if name in ("adam","graf"): continue
            raw=np.loadtxt(path)
            x=raw[raw[:,-1]==0,:6].copy()
            a=x[:,:2]/x[:,2,None];b=x[:,3:5]/x[:,5,None]
            gt=loadmat(DATA/(name+"_vpts.mat"),simplify_cells=True)["validation"]["pts"].T
            ga=gt[:,:2]/gt[:,2,None];gb=gt[:,3:5]/gt[:,5,None]
            # No annotations enter the estimator. Remove exact equivalent copies of validation correspondences.
            identical=np.any((np.max(np.abs(a[:,None,:]-ga[None,:,:]),axis=2)<1e-5)&(np.max(np.abs(b[:,None,:]-gb[None,:,:]),axis=2)<1e-5),axis=1)
            yield "homogr/"+name,a[~identical],b[~identical],np.ones(sum(~identical)),ga,gb
    for name in (EVD_DEV if split=="dev" else EVD_TEST):
        raw=np.loadtxt(DATA/"extremeview"/(name+"_pts.txt"),usecols=(0,1,2,3,4,8))
        ix=np.argsort(raw[:,4],kind="stable"); raw=raw[ix]
        a,b,q=raw[:,:2],raw[:,2:4],raw[:,4]
        gt=raw[:,-1]==1
        yield "evd/"+name,a.copy(),b.copy(),q.copy(),a[gt].copy(),b[gt].copy()

def project(H,a):
    p=a@H[:,:2].T+H[:,2]
    with np.errstate(divide="ignore",invalid="ignore"):
        return p[:,:2]/p[:,2,None]
def error(H,ga,gb):
    if H is None or not np.isfinite(H).all(): return 1000.
    e=np.sqrt(np.mean(np.sum((project(H,ga)-gb)**2,axis=1)))
    return float(min(e,1000.)) if np.isfinite(e) else 1000.

def baseline(a,b,q,seed,mode,t,budget=BUDGET):
    cv2.setRNGSeed(seed)
    h,_=cv2.findHomography(a,b,MODES[mode],float(t),maxIters=int(budget),confidence=.999)
    return h

def scenarios(rows):
    # Each image pair is the independent unit and gets equal weight.
    by={}
    for r in rows: by.setdefault(r["scene"],[]).append(r)
    e=np.array([r["rmse"] for r in rows]);dt=np.array([r["ms"] for r in rows])
    return {"n":len(rows),"scenes":len(by),"mean_log1p":float(np.mean(np.log1p(e))),"median_rmse":float(np.median(e)),"mean_capped_rmse":float(np.mean(e)),"lt5":float(np.mean(e<5)),"lt10":float(np.mean(e<10)),"median_ms":float(np.median(dt))}

def run(split,configurations,repeats,out):
    results={}
    for cfg in configurations:
        name=cfg["name"]; rows=[]
        for scene,a,b,q,ga,gb in dataset(split):
            for i in range(repeats):
                seed=713+i*71
                start=time.perf_counter()
                try:
                    if cfg.get("mode") in MODES: h=baseline(a,b,q,seed,cfg["mode"],cfg["t"])
                    else:
                        from candidate import estimate
                        h=estimate(a,b,q,seed,**cfg["params"])
                except (ValueError,cv2.error,np.linalg.LinAlgError,FloatingPointError):
                    h=None
                rows.append({"scene":scene,"seed":seed,"rmse":error(h,ga,gb),"ms":(time.perf_counter()-start)*1000})
        results[name]={"config":cfg,"summary":scenarios(rows),"rows":rows}
        print(name,results[name]["summary"],flush=True)
        out.write_text(json.dumps({"split":split,"opencv":cv2.__version__,"results":results},indent=2))
    return results

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--split",choices=("dev","test"),default="dev")
    p.add_argument("--configs",type=Path)
    p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    configs=json.loads(a.configs.read_text()) if a.configs else [{"name":f"{m}@{t}","mode":m,"t":t} for m in MODES for t in THRESHOLDS]
    if a.split=="test" and not a.configs: p.error("test requires frozen configurations")
    run(a.split,configs,a.repeats,a.out)

if __name__=="__main__":main()
