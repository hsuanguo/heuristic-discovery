"""Development helpers. No search-time function is needed at deployment."""
from pathlib import Path
from time import perf_counter
import numpy as np
from channel import development
from evaluate import dump, test_files

START = perf_counter()


def literal(x):
    s = f'{x:.5f}'.rstrip('0').rstrip('.')
    return s.removeprefix('0') if s.startswith('0.') else s.replace('-0.', '-.')


def source(body):
    return 'from numpy import*\ndef f(x):\n ' + body.replace('\n', '\n ') + '\n'


def export(name, code):
    compile(code, name, 'exec')
    Path('src', name+'.py').write_bytes(code.encode('ascii'))
    return len(code)


def labels(meta):
    return meta[:, -1].astype(int)


def table(split, func):
    parts = [func(x, labels(meta)) for x, meta in development(split)]
    return [np.concatenate(arrays) for arrays in zip(*parts)]


def peak(x, k, pad=512):
    return abs(np.fft.fft(x**k, pad)).max(1)/x.shape[1]


def best_cut(a, target, cuts, weights=None):
    # Fit 'value < cut' to boolean target. Optional per-frame utility of being correct.
    ok = (a[:, None] < cuts) == target[:, None]
    match = ok.sum(0) if weights is None else weights @ ok
    j = int(np.argmax(match))
    return float(cuts[j]), float(match[j])


def validate(name, methods, base, split='dev'):
    paths = {m: 'src/'+m+'.py' for m in methods}
    return test_files(paths, split, base, name+'.json')


def finish(name, record):
    record['seconds'] = round(perf_counter()-START, 3)
    dump(name, record)
    print('seconds', record['seconds'])
