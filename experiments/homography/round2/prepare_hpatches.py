"""Generate fixed SIFT matches without reading any ground-truth homographies."""
import os
os.environ.setdefault("OMP_NUM_THREADS","1")
os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
import cv2,numpy as np, zipfile,hashlib,json,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
cv2.setNumThreads(1)
ROOT=Path(__file__).resolve().parent
ZIP=ROOT/"hpatches-sequences-release.zip"
CACHE=ROOT/"matches"
PREFIX="hpatches-sequences-release/"
# Names matching prior cases: conservative explicit exclusions by base name.
OLD={"adam","graf","graffiti","boston","bostonlib","bruggesquare","bruggetower","brussels","capitalregion",
     "eiffel","extremezoom","lepoint1","lepoint2","lepoint3","whiteboard","boat","city",
     "cafe","cat","dum","face","fox","girl","grand","index","mag","pkk","shop","there","vin"}

def scenes():
    with zipfile.ZipFile(ZIP) as z:
        names=set(z.namelist())
    return sorted(s.split('/')[1] for s in names if s.startswith(PREFIX) and s.endswith('/1.ppm') and s.split('/')[1][2:].lower() not in OLD and all(PREFIX+s.split('/')[1]+f'/{i}.ppm' in names for i in range(1,7)) and all(PREFIX+s.split('/')[1]+f'/H_1_{i}' in names for i in range(2,7)))

def feature(z,scene,i):
    bytes_=z.read(f"{PREFIX}{scene}/{i}.ppm")
    im=cv2.imdecode(np.frombuffer(bytes_,np.uint8),cv2.IMREAD_GRAYSCALE)
    h,w=im.shape
    factor=min(1.,1200/max(h,w))
    if factor<1:
        im=cv2.resize(im,(round(w*factor),round(h*factor)),interpolation=cv2.INTER_AREA)
    sx=im.shape[1]/w;sy=im.shape[0]/h
    kp,d=cv2.SIFT_create(nfeatures=2500).detectAndCompute(im,None)
    if d is None or len(d)<2:return np.empty((0,2)),np.empty((0,128),np.float32),(h,w)
    d=np.sqrt(d/np.maximum(d.sum(1,keepdims=True),1e-10)).astype('float32')
    p=np.array([k.pt for k in kp],float)
    # OpenCV resize maps pixel centers.
    p=(p+.5)/[sx,sy]-.5
    return p,d,(h,w)

def process(scene):
    cv2.setNumThreads(1)
    result=[]
    with zipfile.ZipFile(ZIP) as z:
        a,d,shape=feature(z,scene,1)
        for i in range(2,7):
            b,e,_=feature(z,scene,i)
            if len(d)<2 or len(e)<2:
                x=np.empty((0,2));y=x.copy();q=np.empty(0)
            else:
                matcher=cv2.BFMatcher(cv2.NORM_L2)
                forward=matcher.knnMatch(d,e,k=2)
                reverse=matcher.match(e,d);back={m.queryIdx:m.trainIdx for m in reverse}
                good=[]
                for m,second in forward:
                    ratio=m.distance/max(second.distance,1e-12)
                    if ratio<=.95 and back.get(m.trainIdx)==m.queryIdx:good.append((ratio,m.queryIdx,m.trainIdx))
                good.sort();good=good[:1000]
                q=np.array([g[0] for g in good]);x=a[np.array([g[1] for g in good],int)];y=b[np.array([g[2] for g in good],int)]
            path=CACHE/f"{scene}_{i}.npz"
            np.savez_compressed(path,a=x,b=y,q=q,shape=np.array(shape))
            result.append((str(path.relative_to(ROOT)),len(q)))
    return scene,result

if __name__=="__main__":
    CACHE.mkdir(exist_ok=True)
    ss=scenes();print('selected sequences',len(ss),flush=True)
    result={}
    with ProcessPoolExecutor(max_workers=5) as pool:
        for s,r in pool.map(process,ss):
            result[s]=r
            print(s, [n for p,n in r],flush=True)
    (ROOT/'results'/'match_manifest.json').write_text(json.dumps({'scenes':result,'zip_sha256':hashlib.sha256(ZIP.read_bytes()).hexdigest(),'pairs':sum(len(v) for v in result.values())},indent=2))
