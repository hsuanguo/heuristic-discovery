"""Locked comparison. A fresh seed is created only after the manifest verifies."""
import argparse
import json
from pathlib import Path
import secrets
from time import perf_counter
import numpy as np
from channel import SPLITS, cells
from evaluate import OUT, digest, load, evaluate, summarize, dump
from select_model import decide

METHODS = ('moment','rings','radial','tiny','lag','balanced','sine','sinc','rmsn',
           'dc','spread','fixed')
MAIN_REPS, EXTRA_REPS = 512,256
CHOSEN, BASE = 'rmsn','radial'


def verify():
    for name in ('protocol','shortlist','manifest'):
        data = json.loads((OUT/(name+'.json')).read_text())
        for row in data['files']:
            p = Path(row['path'])
            if p.stat().st_size!=row['size'] or digest(p)!=row['sha256']:
                raise ValueError(f'changed: {p}')
    choices = json.loads((OUT/'decision.json').read_text())
    if decide(json.loads((OUT/'check.json').read_text())) != CHOSEN or choices['primary']!=CHOSEN:
        raise ValueError('selection changed')
    for k,expected in choices['identities'].items():
        if digest('src/'+k+'.py')!=expected:
            raise ValueError(f'candidate changed: {k}')


def models():
    return {k:load('src/'+k+'.py') for k in METHODS}


def compare(pred, extra):
    result = summarize(pred, list(METHODS), BASE, extra)
    vs = summarize(pred, list(METHODS), CHOSEN, extra)
    for name in METHODS:
        for k,item in result[name].items():
            if isinstance(item,dict):
                item['vs_chosen'] = vs[name][k]['delta']
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--new',action='store_true',help='first locked draw, refuses overwrite')
    p.add_argument('--out',type=Path,default=OUT)
    args = p.parse_args()
    verify()
    seed_file = OUT/'seed.json'
    if args.new:
        with seed_file.open('x',encoding='ascii',newline='\n') as fp:
            seed = secrets.randbits(63)+2**63
            fp.write(json.dumps(dict(seed=seed,manifest=digest(OUT/'manifest.json')))+'\n')
    lock = json.loads(seed_file.read_text())
    if lock['manifest']!=digest(OUT/'manifest.json') or lock['seed'] in [v[0] for v in SPLITS.values()]:
        raise ValueError('bad seed lock')
    start = perf_counter()
    args.out.mkdir(exist_ok=True,parents=True)
    funcs = models()
    for extra,n,title in ((False,MAIN_REPS,'main'),(True,EXTRA_REPS,'stress')):
        pred = evaluate(funcs,lock['seed'],n,extra)
        info = compare(pred,extra)
        # Preserve every paired prediction in cells(extra) order, no pickles.
        np.savez_compressed(args.out/(title+'.npz'),names=np.array(METHODS),
                            keys=np.array(list(cells(extra))),pred=pred)
        (args.out/(title+'.json')).write_text(json.dumps(info,indent=1)+'\n',
                                              encoding='utf-8',newline='\n')
        print(title,{k:v['all']['accuracy'][0] for k,v in info.items()})
        if not extra:
            print('main',CHOSEN,info[CHOSEN]['all'])
    verify()
    seconds = round(perf_counter()-start,3)
    print('seconds',seconds)
    (args.out/'elapsed.json').write_text(json.dumps(dict(seconds=seconds))+'\n',
                                         encoding='ascii',newline='\n')


if __name__=='__main__':
    main()
