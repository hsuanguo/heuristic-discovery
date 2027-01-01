"""Systematic radial probes. Each candidate is fitted on fit only."""
from common import np, source, literal as L, export, finish, validate
from channel import development
from common import labels


def fit_data(split='fit', qam=True):
    parts, targets = [], []
    for x, meta in development(split):
        y = labels(meta)
        mask = (y>=3) if qam else (y>=0)
        r = abs(x[mask])
        r /= np.sqrt((r*r).mean(1, keepdims=True))
        parts.append(np.tile(r, (1, 256//r.shape[1])))
        targets.append(y[mask])
    return np.vstack(parts), np.concatenate(targets)


def optimize(z, weight):
    # Utility gained by taking branch. Quantized thresholds prevent fitting tiny fluctuations.
    idx = np.clip(np.floor(z*100).astype(int)+100,0,200)
    counts = np.bincount(idx, weights=weight, minlength=201)
    curve = np.cumsum(counts)[:-1]
    out = []
    for sign, gains in (('<',curve), ('>',weight.sum()-curve)):
        i = int(gains.argmax())
        out.append((int(gains[i]), sign, (i-99)/100))
    return max(out)


def probes(r, which):
    # r is normalized magnitude, one or two copies of each frame. No label input.
    for power in (.5, .75, 1, 1.25, 1.5, 2):
        a = r**power
        form = 'r' if power==1 else 'r**'+L(power)
        for k in range(5, 33 if which==3 else 50):
            if k*power < (6 if which==3 else 12) or k*power > (24 if which==3 else 37):
                continue
            angle = k*a
            s, c = np.sin(angle), np.cos(angle)
            for w, tag in [(1, ''), (r,'r*'), (1/(r+.2),'1/(r+.2)*')]:
                u, v = (w*s).mean(1), (w*c).mean(1)
                yield f'mean({tag}sin({k}*{form}))', u
                yield f'mean({tag}cos({k}*{form}))', v
                yield f'abs(mean({tag}exp({k}j*{form})))', np.hypot(u,v)
                for phase in (-1.2,-.8,-.4,.4,.8,1.2):
                    ph = ('+' if phase>0 else '')+L(phase)
                    yield f'mean({tag}cos({k}*{form}{ph}))', v*np.cos(phase)-u*np.sin(phase)


def bank(r, y, which, fallback):
    weight = (y==which).astype(int)-(y==fallback)
    records = []
    for expr, z in probes(r,which):
        gain, sign, t = optimize(z, weight)
        cond = expr+sign+L(t)
        records.append(dict(gain=gain, cond=cond, size=len(cond)))
    records.sort(key=lambda a:(-a['gain'],a['size']))
    front = []
    for item in records:
        if not front or item['size'] < front[-1]['size']:
            front.append(item)
    return dict(tests=len(records), front=front, top=records[:6])


def predict_cond(expr,r):
    # Only expressions emitted by probes(). Use per-row mean on the final axis.
    return eval(expr,dict(mean=lambda a:a.mean(1),cos=np.cos,sin=np.sin,exp=np.exp,r=r))


def choose(records, limit):
    return next(v['cond'] for v in records['front'] if v['size']<=limit)


def search():
    r,y = fit_data()
    sel = y>3
    high = bank(r[sel],y[sel],4,5)
    results = {'high':high}
    print('high', high['front'])
    for name,budget in [('short',20),('long',99)]:
        cut = choose(high,budget)
        low = bank(r,y,3,5-predict_cond(cut,r))
        results[name] = low
        print(name,low['front'])
    finish('projections.json',results)


if __name__=='__main__':
    search()
