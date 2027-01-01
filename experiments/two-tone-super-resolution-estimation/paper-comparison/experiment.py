import os
os.environ.update(OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")
import numpy as np,hashlib,csv,time,sys
from concurrent.futures import ProcessPoolExecutor
from estimators import t,estimate,unitary
from pathlib import Path
D=Path('out');D.mkdir(exist_ok=True)
# Section III and V, two slices of the green-red phase diagrams.
# Every trial record is evaluated, including all unresolved cases.
primary=[
 (0,10,range(450,1351,50)), (0,50,range(850,1851,50)), (0,100,range(1100,2251,50)),
 (72,2,range(60,321,20)),(72,6,range(100,421,20)),(72,10,range(140,481,20))]
noisecheck=[(0,10,range(550,1251,50)),(72,10,range(180,501,20))]
grids=[(0,10,[650,750,850,950]),(72,10,[200,240,280,320])]
def draw(angle,s,d,rep=0,law='disk',N=10000):
    # Same Monte Carlo nuisance draws across spacings within each slice.
    # Units for s and d in input are 1/1000.
    seed=126831000+angle*1000+s*4+rep
    rng=np.random.default_rng(seed)
    d=d/1000
    center=rng.uniform(-np.pi/2+d/2,np.pi/2-d/2,N)
    loc=center[:,None]+np.array([-.5,.5])*d
    ph=rng.uniform(-np.pi,np.pi,N)
    side=rng.choice([-1,1],N)
    r=rng.uniform(0,1,(N,10));w=rng.uniform(-np.pi,np.pi,(N,10))
    z=np.exp(1j*ph[:,None])*(np.exp(1j*((center-side*d/2)[:,None]*t+angle*np.pi/180))+3*np.exp(1j*(center+side*d/2)[:,None]*t))
    noise=s/1000*np.exp(1j*w)*(np.sqrt(r) if law=='disk' else .999999)
    assert np.max(abs(noise))<s/1000
    return z+noise,loc,seed
def measure(args):
    angle,s,d,law,R,rep,orig=args
    y,loc,seed=draw(angle,s,d,rep,law)
    pred={'UE':unitary(y),'UE5':unitary(y,m=5)}
    pred['UEbox']=np.clip(pred['UE'],-np.pi/2,np.pi/2)
    out=np.vstack([estimate(y[i:i+128],R) for i in range(0,len(y),128)])
    pred.update(ML=out[:,0],SoftBox=out[:,1],MLcap=out[:,2])
    if orig:
        pred['Soft']=np.vstack([estimate(y[i:i+128],192,True)[:,1] for i in range(0,len(y),128)])
    # The optimal assignment for the max error on a line is the sorted one.
    err={k:np.max(abs(np.sort(v,axis=1)-loc),axis=1) for k,v in pred.items()}
    hit={k:e<d/2000 for k,e in err.items()}
    counts={k:int((~h).sum()) for k,h in hit.items()}
    h=hashlib.sha256(y.astype('<c16').tobytes()).hexdigest()
    key=f'{angle}_{s}_{d}_{law}_{R}_{rep}'
    np.savez_compressed(D/(key+'.npz'),truth=loc,**pred)
    rows=[]
    for k in pred:
        delta=hit['SoftBox']*1.-hit[k]
        se=delta.std(ddof=1)/np.sqrt(len(y))
        rows.append([key,angle,s/1000,d/1000,law,R,rep,seed,k,len(y),counts[k],float(hit[k].mean()),int(counts[k]==0),int(sum(delta>0)),int(sum(delta<0)),delta.mean(),1.96*se,int((~np.isfinite(err[k])).sum()),h])
    return rows,counts
def jobs(name):
    sets={'main':(primary,'disk',288,0,True),'rim':(noisecheck,'rim',288,0,False),'fine':(grids,'disk',576,0,False)}
    cases,law,R,rep,orig=sets[name]
    return [(a,s,d,law,R,rep,orig) for a,s,ds in cases for d in ds]
def run(name,j):
    first=time.monotonic()
    with ProcessPoolExecutor(int(os.environ.get('WORKERS',4))) as p,open(D/(name+'.csv'),'w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('id angle sigma gap law density rep seed method n misses hit pass softbox_only baseline_only delta half95 nonreal sha256'.split())
        for i,(rows,counts) in enumerate(p.map(measure,j)):
            print(i+1,rows[0][0],counts,round(time.monotonic()-first,1),flush=True)
            writer.writerows(rows);f.flush()
if __name__=='__main__':
    for a in sys.argv[1:] or ['main','rim','fine']:run(a,jobs(a))
