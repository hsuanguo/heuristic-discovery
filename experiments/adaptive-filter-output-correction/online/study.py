"""Predeclare, freeze and replay an offline comparison. The manifest includes the transitive JS imports."""
from pathlib import Path
import sys,os,subprocess,time,hashlib,json,gzip,datetime,secrets
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'mismatch/src'))
import importlib.util
_spec=importlib.util.spec_from_file_location('original_ledger',HERE.parent/'mismatch/src/study.py')
upstream=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(upstream)
upstream.ROOT=HERE
upstream.RES=D=HERE/'results'
upstream.EVENTS=HERE/'experiments.jsonl'
D.mkdir(exist_ok=True)
save=upstream.save
read=upstream.read
def ensure_limits():
    for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','OMP_NUM_THREADS','BLIS_NUM_THREADS'):
        os.environ[k]='1'
ensure_limits()
def dispatch(id,replay=False):
    plan=read(D/(id+'.plan.json'))
    if not replay:
        files=[HERE/'CONTRACT.md',D/(id+'.plan.json'),HERE/'study.py',HERE.parent/'mismatch/src/study.py']
        stamp=upstream.lock(id,files+[HERE/p for p in plan['files']])
        upstream.append(dict(trial_id=id,status='planned',hypothesis=plan['hypothesis'],hypothesis_scope='general',
           mechanism=plan['mechanism'],predicted_observable=plan['prediction'],falsifier=plan['falsifier'],
           candidate_revision=stamp,evaluator_revision=stamp,split=plan['split'],
           command=plan['command']+' '+id,seed_or_group_ids=[plan['seed']+' '+plan['units']],
           constraints={'adoption':plan['adoption']}))
    upstream.freeze.verify(upstream.ECHO,upstream.manifest(id))
    if not replay:save(D/(id+'.seed.json'),{'seed':secrets.token_hex(16) if plan['seed']=='FRESH' else plan['seed']})
    started=time.perf_counter()
    argv=plan['command'].split()
    if argv[0]=='python':argv[0]=sys.executable
    run=subprocess.run(argv+[id]+(['--verify'] if replay else []),cwd=HERE,text=True,encoding='utf-8',errors='replace',
                       stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    duration=time.perf_counter()-started
    if not replay:
        cost={'seconds':duration,'exit_code':run.returncode,'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
        save(D/(id+'.cost.json'),cost)
        (D/(id+'.log')).write_text(run.stdout,encoding='utf8')
    print(run.stdout,flush=True)
    if run.returncode:
        if not replay:
            upstream.append(dict(trial_id=id,status='failed',decision='reject',hypothesis_verdict='inconclusive',
              failure_or_limitation='Runtime failure, see results/'+id+'.log',evidence=['results/'+id+'.log'],cost=cost))
        raise SystemExit(run.returncode)
    print('seconds',duration)
def finish(id,decision,verdict,reason,limit,nxt):
    a=read(D/(id+'.json'))['metrics']
    ev=['results/'+id+'.'+t for t in ('plan.json','lock.json','seed.json','json','cost.json','log','jsonl.gz') if (D/(id+'.'+t)).exists()]
    upstream.freeze.verify(upstream.ECHO,upstream.manifest(id))
    upstream.append(dict(trial_id=id,status='completed',metrics=a,decision=decision,hypothesis_verdict=verdict,
      reason=reason,failure_or_limitation=limit,next_experiment=nxt,cost=read(D/(id+'.cost.json')),evidence=ev))
def output(id,summary,records=None):
    verify='--verify' in sys.argv
    if records is not None:
        data=('\n'.join(json.dumps(r,allow_nan=False,separators=(',',':')) for r in records)+'\n').encode()
        p=D/(id+'.jsonl.gz')
        if verify:assert gzip.decompress(p.read_bytes())==data
        else:
            with p.open('xb') as f:f.write(gzip.compress(data,compresslevel=6,mtime=0))
    p=D/(id+'.json')
    if verify: assert read(p)==json.loads(json.dumps(summary,allow_nan=False)),id
    else:save(p,summary)
    print(json.dumps(summary['metrics'],allow_nan=False))
if __name__=='__main__':
    opt=sys.argv[1:]
    if not opt:upstream.check()
    elif opt[0]=='close':finish(*opt[1:])
    else:dispatch(opt[0],'--verify' in opt)
