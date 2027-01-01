"""Use even symbols to discard the sign of the fourth-power frequency alias."""
from common import np, source, literal as L, table, export, finish, validate


def features(x, y):
    rows = []
    for v in np.array_split(x,len(x)//96):
        a = np.fft.fft(v**4,4096)
        k = abs(a).argmax(1)
        z = v*np.exp(-.25j*(np.angle(-a[np.arange(len(k)),k,None]) +
                     np.pi*k[:,None]*np.arange(v.shape[1])/2048))
        z /= np.std(v,axis=1,keepdims=True)
        rows.append(z)
    z = np.vstack(rows)
    h = np.tile(z.view(float),(1,256//x.shape[1]))
    return y, h, abs((z[:,::2]**2).mean(1))


def compact(t):
    freqs = ','.join(L(v) for v in t[:4])
    biases = ','.join(k+'-'+L(v) for k,v in zip('bc',t[5:7]))
    return source('a=fft.fft(x**4,4096);k=argmax(abs(a))\n'
                  'z=x*exp(-.25j*(angle(-a[k])+pi*k*arange(x.size)/2048))/(std(x)or 1)\n'
                  f'b,c,d,e=mean(-cos(outer([{freqs}],z.view(float))),1)\n'
                  f'return argmax([abs(mean(z[::2]**2))-{L(t[4])},{biases},d,e,{L(t[7])}])')


def search(y,h,ms):
    grids = [np.arange(38,61)/10,np.arange(22,47)/10,np.arange(94,109,2)/10,
             np.arange(194,213,2)/10,np.arange(1,9)/10,np.arange(10,55,2)/100,
             np.arange(2,35,2)/100,np.arange(5,19)/100]
    f = {v:-np.cos(v*h).mean(1) for group in grids[:4] for v in group}
    def score(t):
        a,b,c,d = (f[k] for k in t[:4])
        z = np.array([ms-t[4],a-t[5],b-t[6],c,d,np.full(len(ms),t[7])])
        return int((z.argmax(0)==y).sum())
    records, tested = [],0
    for a,b in [(5,3),(4,3.6),(5.3,3.2),(4.7,3.7)]:
        t = [a,b,10,20,.3,.3,.1,.1]
        for _ in range(4):
            for j in (6,5,4,0,1,2,3,7):
                trials = [t[:j]+[v]+t[j+1:] for v in grids[j]]
                trials = [u for u in trials if len(compact(u))<=256]
                tested += len(trials)
                t = max(trials, key=lambda u:(score(u),-len(compact(u))))
        records.append(dict(hits=score(t),code=compact(t)))
    best = max(records,key=lambda u:(u['hits'],-len(u['code'])))
    print(records)
    export('bias',best['code'])
    validate('bias_dev',['sinc','bias'],'sinc')
    finish('bias_fit.json',dict(searches=records,tests=tested))


if __name__=='__main__':
    search(*table('fit',features))
