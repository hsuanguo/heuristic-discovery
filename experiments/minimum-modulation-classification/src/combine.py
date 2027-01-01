"""Compose two small radial combs with a PSK decision. Emit real Python, not a DSL."""
from common import np, source, literal as L, table, export, finish, validate
from projections import fit_data

HEAD = ('m=mean;r=abs(x);r/=sqrt(m(r*r))\n'
        'h=lambda k:abs(fft.fft(exp(k*angle(x))*r*r,512)).max()/len(x)\n')


def combine(gate, q, a, b, head=HEAD):
    return source(head+f'return 0 if h(2j)>.5 else 1+(h(4j)<{L(q)})if {gate} else 3 if {a} else 5-({b})')


def signal(x,y):
    r = abs(x)
    r /= np.sqrt(np.mean(r*r,axis=1,keepdims=True))
    def power(k):
        return abs(np.fft.fft(np.exp(k*np.angle(x))*r*r,512)).max(1)/x.shape[1]
    return y,power(2j),power(4j),np.tile(r,(1,256//x.shape[1]))


def combs(r, y):
    bank = {}
    for freq in np.arange(28, 78):
        if 43<freq<57:
            continue
        k = freq/10
        z = np.sinc(k*r).mean(1)
        for threshold in range(-24 if k<5 else -12,4):
            bank[f'm(sinc({L(k)}*r))<{L(threshold*.001)}'] = (k<5, z<threshold*.001)
    for k in (10,11,19,20,21):
        for fn in ('sin','cos'):
            z = getattr(np,fn)(k*r).mean(1)
            for t in range(-20,-2):
                bank[f'm({fn}({k}*r))<{L(t*.01)}'] = (k<15,z<t*.01)
    return bank


def best_pair(bank, y, which):
    def get(a):
        codes = [k for k,v in bank.items() if v[0]==a and (which=='any' or ('sinc' in k)==(which=='sinc'))]
        return codes,np.array([bank[k][1] for k in codes], dtype=float)
    ca,a = get(True)
    cb,b = get(False)
    hits = (a@(y==3))[:,None]+(1-a)@((y==4)*b+(y==5)*(1-b)).T
    cost = np.array(list(map(len,ca)))[:,None]+np.array(list(map(len,cb)))
    i,j = np.unravel_index((hits*100-cost).argmax(), hits.shape)
    return dict(a=ca[i],b=cb[j],fit_hits=int(hits[i,j]),count=hits.size)


def gate_bank(r):
    s = r.std(1)
    # The sign convention below always takes the PSK branch for larger values.
    for high, value, grid in [('m(r**4)', (r**4).mean(1), np.arange(2.6,4.26,.1)),
                              ('std(r*r)', (r*r).std(1), np.arange(1.6,2.96,.05)),
                              ('std(r**3)', (r**3).std(1), np.arange(2.8,6.6,.2))]:
        for c in grid:
            yield high, value-c*s, L(c)+'*std(r)', c
    for t in np.arange(.35,.66,.025):
        yield 'm(r<'+L(t)+')', -(r<t).mean(1), '', None


def gates(y, p, q, r, guess):
    selected = p<=.5
    fixed = int(((~selected)&(y==0)).sum())
    vote = np.arange(24,42)*.01
    qam_hits = ((y==guess)&selected)
    diffs = (((y[:,None]==np.where(q[:,None]<vote,2,1))&selected[:,None]).astype(float)
             -qam_hits[:,None])
    records = []
    for left, z, right, c in gate_bank(r):
        # Fit thresholds to tenths of a percent in the observed overlap.
        t = np.unique(np.round(np.quantile(z, np.arange(.38,.82,.005)),3))
        hits = (z[:,None]>t).astype(float).T @ diffs + fixed + qam_hits.sum()
        for i,threshold in enumerate(t):
            j = hits[i].argmax()
            if c is None:
                expr = left+'<'+L(-threshold)
            else:
                bias = (('+' if threshold>0 else '')+L(threshold)) if threshold else ''
                expr = left+'>'+right+bias
            records.append(dict(gate=expr, q=vote[j], fit_hits=int(hits[i,j])))
    return sorted(records, key=lambda k:(-k['fit_hits'], len(k['gate']))), len(records)*len(vote)


def main():
    y,p,q,r = table('fit',signal)
    high = y>=3
    bank = combs(r[high],y[high])
    results = {}
    outputs = []
    for branch in ('sine','sinc','any'):
        pair = best_pair(bank,y[high],branch)
        a,b = pair['a'],pair['b']
        guess = np.zeros_like(y)-1
        guess[high] = np.where(bank[a][1],3,5-bank[b][1])
        choices,cost = gates(y,p,q,r,guess)
        for spec in choices:
            code = combine(spec['gate'],spec['q'],a,b)
            if len(code)<=256:
                break
        else:
            raise RuntimeError('no feasible tree')
        print(branch,pair,spec,len(code),code)
        results[branch] = dict(pair=pair,selected=spec,leaders=choices[:5],tests=cost,code=code)
        if branch=='any' and code in [results[k]['code'] for k in outputs]:
            continue
        export(branch,code)
        outputs.append(branch)
    validate('combine_dev',['gate',*outputs],'gate')
    finish('combine_fit.json',results)


if __name__=='__main__':
    main()
