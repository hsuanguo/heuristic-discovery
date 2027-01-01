"""Replay historical scripts in a fresh directory, never overwrite the frozen study."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import json
import os
from evaluate import digest

SCRIPTS = ['baselines','reference','gates','projections','combine','align','offsets',
           'ideal','adapt','fold','compact','angular','balance','select_model','ablate']
DEPENDENCIES = ['common','channel','evaluate']
ARTIFACTS = ['radial','moment','rings','gate','early','sinc','sine','axis','bias',
             'rmsn','rmsfix','avgn','avgfix','folded','lag','tiny','pure','shift','joint',
             'balanced','dc','spread','fixed']


def replay(directory):
    directory.mkdir(parents=True,exist_ok=False)
    (directory/'src').mkdir()
    (directory/'results').mkdir()
    for name in SCRIPTS+DEPENDENCIES:
        file = Path('src',name+'.py')
        shutil.copyfile(file,directory/file)
    env = dict(os.environ,OPENBLAS_NUM_THREADS='1',PYTHONUTF8='1')
    for name in SCRIPTS:
        with (directory/(name+'.txt')).open('wb') as f:
            subprocess.run([sys.executable,'src/'+name+'.py'],cwd=directory,env=env,
                           stdout=f,stderr=subprocess.STDOUT,check=True)
        print('ran',name,flush=True)
    for name in ARTIFACTS:
        p = Path('src',name+'.py')
        if digest(p)!=digest(directory/p):
            raise RuntimeError(f'code differs: {p}')
    measurements = sorted((directory/'results').glob('*.json'))
    for p in measurements:
        expected = json.loads((Path('results')/p.name).read_text())
        actual = json.loads(p.read_text())
        for d in (expected,actual):
            d.pop('seconds',None)
        if expected!=actual:
            raise RuntimeError(f'measurements differ: {p}')
    print(f'confirmed {len(ARTIFACTS)} source files and {len(measurements)} JSON records excluding elapsed time')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory',type=Path,help='new replay directory')
    replay(parser.parse_args().directory)
