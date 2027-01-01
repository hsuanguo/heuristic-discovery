"""Create append-only study records. Use from the mismatch folder."""
from pathlib import Path
import argparse, datetime, hashlib, json, os, re, subprocess, sys, time
ROOT=Path(__file__).resolve().parents[1]
ECHO=ROOT.parent
REPO=ECHO.parents[1]
SCRIPTS=REPO/'skills/heuristic-discovery/scripts'
sys.path.insert(0,str(SCRIPTS))
import freeze, check_run
EVENTS=ROOT/'experiments.jsonl'
RES=ROOT/'results'

def save(p,v):
    with p.open('x',encoding='utf8',newline='\n') as f:
        f.write(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')

def read(p):
    return json.loads(p.read_text('utf8'))

def append(data):
    line=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    old=EVENTS.read_text('utf8').splitlines() if EVENTS.exists() else []
    check_run.check([*old,line])
    with EVENTS.open('a',encoding='utf8',newline='\n') as f:
        f.write(line+'\n')
    print('ledger',data['trial_id'],data['status'],flush=True)

def inputs(items):
    work=list(items)
    seen=set()
    while work:
        p=Path(work.pop()).resolve(strict=True)
        name=p.relative_to(ECHO).as_posix()
        if name in seen:continue
        seen.add(name)
        if p.suffix=='.mjs':
            for dep in re.findall(r"""(?:from\s*|import\s*)['"](\.[^'"]+\.mjs)['"]""",p.read_text('utf8')):
                work.append(p.parent/dep)
    return sorted(seen)

def manifest(name):
    return RES/(name+'.lock.json')
def lock(name,files):
    path=manifest(name)
    freeze.create(ECHO,path,inputs(files))
    freeze.verify(ECHO,path)
    return path.name+' sha256='+hashlib.sha256(path.read_bytes()).hexdigest()

def addplan(plan,idea,mechanism,pred,falsifier,adoption,extra=()):
    name=plan['id']
    path=RES/(name+'.plan.json')
    save(path,plan)
    stamp=lock(name,[ROOT/'CONTRACT.md',path,ROOT/'src/run.mjs',ROOT/'src/study.py',
                     ROOT/('src/'+plan['module']+'.mjs'),*extra])
    seed=plan['seed']
    command='node src/run.mjs '+name+(' --new' if seed=='FRESH' else '')
    events=dict(trial_id=name,status='planned',hypothesis=idea,mechanism=mechanism,
        predicted_observable=pred,falsifier=falsifier,hypothesis_scope='general',
        command=command,candidate_revision=stamp,evaluator_revision=stamp,
        split=plan['split'],seed_or_group_ids=[seed+' groups 0..'+str(plan['groups']-1)],
        constraints={'adoption':adoption})
    append(events)
    subprocess.run(command.split(),cwd=ROOT,check=True)

def finish(name,metrics,decision,verdict,reason,limits,nxt,more=()):
    tags=['plan.json','lock.json','json','jsonl.gz','cost.json']
    if (RES/(name+'.seed.json')).exists():tags.append('seed.json')
    evidence=['results/'+name+'.'+t for t in tags]+list(more)
    assert all((ROOT/f).is_file() for f in evidence)
    freeze.verify(ECHO,manifest(name))
    append(dict(trial_id=name,status='completed',metrics=metrics,decision=decision,
        hypothesis_verdict=verdict,reason=reason,failure_or_limitation=limits,
        next_experiment=nxt,cost=read(RES/(name+'.cost.json')),evidence=evidence))

def check():
    lines=EVENTS.read_text('utf8').splitlines()
    check_run.check(lines,final=True)
    for line in lines:
        d=json.loads(line)
        if d['status']=='planned':
            p=manifest(d['trial_id'])
            freeze.verify(ECHO,p)
            assert hashlib.sha256(p.read_bytes()).hexdigest() in d['candidate_revision']
        for f in d.get('evidence',[]):assert (ROOT/f).is_file()
    print('Verified closed ledger and',len(lines)//2,'input manifests.')

if __name__=='__main__':check()
