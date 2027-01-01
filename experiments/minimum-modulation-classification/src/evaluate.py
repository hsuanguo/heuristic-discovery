"""Evaluate one IQ frame at a time. Only run audited local Python files."""
from pathlib import Path
import json
import hashlib
import numpy as np
from channel import cells, panel, NAMES, SPLITS, MAIN, SNRS

OUT = Path('results')


def dump(name, data):
    (OUT/name).write_text(json.dumps(data, ensure_ascii=False, indent=2,
                                     allow_nan=False)+'\n', encoding='utf-8', newline='\n')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    blob = Path(path).read_bytes()
    if len(blob) > 256:
        raise ValueError(f'{path}: {len(blob)} bytes')
    scope = {}
    exec(compile(blob, str(path), 'exec'), scope)
    return scope['f']


def run(f, x):
    y = x.copy()
    y.setflags(write=False)
    p = f(y)
    if not np.array_equal(x, y):
        raise ValueError('input changed')
    if type(p) is bool or not isinstance(p, (int, np.integer)) or not 0 <= p < 6:
        raise ValueError(f'invalid label {p!r}')
    return int(p)


def evaluate(methods, seed, reps, extra=False):
    keys, rows = [], []
    for key, frames in panel(seed, reps, extra):
        keys.append(key)
        rows.append([[run(f, x) for x in frames] for f in methods.values()])
    pred = np.asarray(rows, dtype=np.uint8).transpose(1, 0, 2)
    if keys != list(cells(extra)) or pred.shape != (len(methods), len(keys), reps):
        raise ValueError('incomplete panel')
    return pred


def estimate(z):
    # Equal cell weights. Repeated trials are independent within and between cells.
    k, n = z.shape
    avg = float(z.mean()) * 100
    half = float(196 * np.sqrt(z.var(axis=1, ddof=1).sum()/n)/k)
    return [round(v, 6) for v in (avg, avg-half, avg+half)]


def summarize(pred, names, base, extra=False):
    keys = list(cells(extra))
    if (pred.ndim != 3 or pred.shape[:2] != (len(names), len(keys)) or pred.shape[-1] < 2
            or not np.issubdtype(pred.dtype, np.integer) or pred.min() < 0 or pred.max() >= 6):
        raise ValueError('invalid predictions')
    length, mode, db, label = (np.array(v) for v in zip(*keys))
    correct = (pred == label[None, :, None]).astype(np.int8)
    groups = {'all': np.ones(len(keys), dtype=bool)}
    for field in (length, mode, db):
        groups.update({str(v): field == v for v in np.unique(field)})
    for m in np.unique(mode):
        for d in np.unique(db[mode == m]):
            groups[f'{m}/{d}'] = (mode == m) & (db == d)
    for n in np.unique(length):
        for d in np.unique(db):
            groups[f'{n}/{d}'] = (length == n) & (db == d)
    groups.update({name: label == j for j, name in enumerate(NAMES)})
    result = {}
    for i, name in enumerate(names):
        item = {}
        for key, mask in groups.items():
            x, b = correct[i, mask], correct[names.index(base), mask]
            item[key] = dict(n=x.size, hits=int(x.sum()), accuracy=estimate(x),
                             delta=estimate(x-b), wins=int((x>b).sum()), losses=int((x<b).sum()))
        matrix = np.zeros((6, 6), dtype=int)
        np.add.at(matrix, (label[:, None], pred[i]), 1)
        item['confusion'] = matrix.tolist()
        result[name] = item
    return result


def test_files(paths, split, base, output):
    funcs = {name: load(path) for name, path in paths.items()}
    pred = evaluate(funcs, *SPLITS[split])
    info = summarize(pred, list(paths), base)
    for name, path in paths.items():
        info[name].update(size=Path(path).stat().st_size, sha256=digest(path))
        print(name, info[name]['size'], info[name]['all'], info[name]['confusion'])
    dump(output, info)
    return info
