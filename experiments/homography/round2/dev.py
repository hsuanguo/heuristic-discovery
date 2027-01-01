"""Second-round development only. Previously used EVD test is now development."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('OMP_NUM_THREADS','1')
import sys,json,time,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'lab'))
import benchmark as b, extended
from adaptive import estimate
from eiv import estimate as estimate_eiv
import numpy as np

def scenarios():
    yield from b.dataset('dev')
    yield from b.dataset('test')

def synthetic(seed=708):
    # Independently generated development regression: reduced and projective models.
    rng=np.random.default_rng(seed)
    from candidate import apply
    for kind in ['identity','translation','similarity','affine','projective']:
      for q in range(4):
        a=rng.uniform([0,0],[900,650],(200,2))
        if kind=='identity':H=np.eye(3)
        elif kind=='translation':H=np.array([[1.,0.,rng.uniform(-50,50)],[0,1.,rng.uniform(-30,30)],[0,0,1.]])
        elif kind=='similarity':
          theta=rng.uniform(-.2,.2);s=rng.uniform(.85,1.15);c=s*np.cos(theta);d=s*np.sin(theta)
          H=np.array([[c,-d,30],[d,c,20],[0,0,1.]])
        elif kind=='affine':H=np.array([[1.05,.1,35],[-.02,.98,20],[0,0,1.]])
        else:H=np.array([[1.1,.2,20],[-.1,.9,10],[rng.uniform(-.0005,.0005),rng.uniform(-.0005,.0005),1.]])
        corners=np.array([[0,0],[899,0],[899,649],[0,649]],float)
        target=apply(H,corners)
        c=apply(H,a)+rng.normal(0,.6,(len(a),2));out=rng.choice(len(a),size=int(len(a)*(.15+.15*q)),replace=False)
        c[out]=rng.uniform([0,0],[900,650],(len(out),2))
        quality=rng.uniform(.4,.95,len(a));quality[out]=rng.uniform(.55,.98,len(out))
        ix=np.argsort(quality)
        yield "synthetic/"+kind+str(q),a[ix],c[ix],quality[ix],corners,target

def run(cfgs,out,include_synth=True):
    result={}
    cases=list(scenarios())+(list(synthetic()) if include_synth else [])
    for cfg in cfgs:
      rows=[]
      for scene,a,c,q,ga,gb in cases:
        for seed in ([713] if scene.startswith('synthetic/') else [713,784]):
          t=time.perf_counter();kind='baseline'
          try:
            if cfg['mode']=='adaptive':H,kind=estimate(a,c,q,seed,return_meta=True,**cfg['params'])
            elif cfg["mode"]=="eiv":H,kind=estimate_eiv(a,c,q,seed,return_meta=True,**cfg["params"])
            else:H=b.baseline(a,c,q,seed,cfg['mode'],cfg['t'])
          except Exception as e:H=None;kind='failed'
          rows.append({'scene':scene,'seed':seed,'rmse':b.error(H,ga,gb),'ms':(time.perf_counter()-t)*1000,'kind':kind})
      real=[r for r in rows if not r['scene'].startswith('synthetic/')]
      synth=[r for r in rows if r['scene'].startswith('synthetic/')]
      result[cfg['name']]={'config':cfg,'real':b.scenarios(real),'synthetic':b.scenarios(synth) if synth else {},'rows':rows}
      print(cfg['name'],result[cfg['name']]['real'],result[cfg['name']]['synthetic'],flush=True)
      out.write_text(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--configs',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();run(json.loads(args.configs.read_text()),args.out)
