"""Try a carrier estimate shared by all four real-axis lattice probes."""
from common import np, table, source, literal as L, export, finish, validate
from combine import signal
from evaluate import summarize, cells


def axes(x,y):
    out = []
    # Bound working memory. Wrap negative bins before dividing the phase by four.
    for v in np.array_split(x,len(x)//96):
        a = np.fft.fft(v**4,4096)
        k = abs(a).argmax(1)
        z = v*np.exp(-.25j*np.angle(-a[np.arange(len(k)),k,None]) -
                     .5j*np.pi*np.fft.fftfreq(4096)[k,None]*np.arange(v.shape[1]))
        z /= np.sqrt((abs(v)**2).mean(1,keepdims=True))
        out.append(z)
    z = np.vstack(out)
    r = z.view(float)
    h = np.tile(r,(1,512//r.shape[1]))
    ms = abs((z*z).mean(1))
    return (*signal(x,y),h,ms)


def compact(t):
    frequencies = ','.join(L(v) for v in t[1:5])
    return source('a=fft.fft(x**4,4096);k=argmax(abs(a))\n'
                  'z=x*exp(-.25j*angle(-a[k])-.5j*pi*fft.fftfreq(4096)[k]*arange(x.size))/sqrt(mean(abs(x)**2))\n'
                  f'return argmax([{L(t[0])}*abs(mean(z*z)),*mean(-cos(outer([{frequencies}],z.view(float))),1),{L(t[5])}])')


def fit(y, p, q, r, h, ms):
    ranges = [np.arange(10,19)/10,np.arange(38,61)/10,np.arange(25,45)/10,
              np.arange(92,111,2)/10,np.arange(190,219,2)/10,np.arange(5,36)/100]
    f = {v: -np.cos(v*h).mean(1) for group in ranges[1:5] for v in group}
    def score(t):
        z = np.array([t[0]*ms, *(f[v] for v in t[1:5]), np.full(len(y), t[5])])
        return int((z.argmax(0)==y).sum())
    t = [1.2,5,3.6,10,20,.16]
    tested = 0
    for _ in range(3):
        for j in (5,2,1,0,3,4):
            trials = [t[:j]+[v]+t[j+1:] for v in ranges[j]]
            trials = [u for u in trials if len(compact(u))<=256]
            tested += len(trials)
            t = max(trials, key=lambda u:(score(u),-len(compact(u))))
    # Compare QAM only, keeping the C phase and dispersion gate in place.
    cuts = []
    for label in [3,4]:
        mask = y>=label
        best = max((int(((f[v][mask]>cut)==(y[mask]==label)).sum()), v,cut)
                   for v in ranges[label] for cut in np.arange(6,31)/100)
        cuts.append(best[1:])
    return t, score(t), tested, cuts


def diagnostic(y, p, q, r, h, ms, cuts):
    a,b = [-np.cos(v*h).mean(1)>cut for v,cut in cuts]
    gate = (r*r).std(1)>2.7*r.std(1)-.256
    cf = np.where(np.sinc(3.5*r).mean(1)<-.015,3,5-(np.sinc(6.9*r).mean(1)<-.004))
    grid = np.where(a,3,5-b)
    full = [np.where(p>.5,0,np.where(gate,1+(q<.29),z)) for z in (cf,grid)]
    return summarize(np.array(full).reshape(2,len(list(cells())),-1),['sinc','hybrid'],'sinc')


def main():
    params, hits, count, cuts = fit(*table('fit',axes))
    code = compact(params)
    print(hits,code)
    export('axis',code)
    validate('axis_dev',['sinc','axis'],'sinc')
    result = diagnostic(*table('dev',axes),cuts)
    print(cuts,result['hybrid']['all'],result['hybrid']['confusion'])
    finish('alignment.json',dict(dev=result,tests=count,code=code,fit_hits=hits,cuts=cuts))


if __name__=='__main__':
    main()
