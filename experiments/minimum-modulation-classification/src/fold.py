"""Put an amplitude statistic back into the carrier-corrected tree."""
from common import np, source, table, literal as L, export, finish, validate
from offsets import features


def emit(t):
    f,g,h,j,a,b,c,d=t
    bias = '' if c==0 else '-'+L(c)
    return source('m=mean;a=fft.fft(x**4,4096);k=argmax(abs(a))\n'
                  'z=x*exp(-.25j*(angle(-a[k])+pi*k*r_[:x.size]/2048))/m(abs(x))\n'
                  f"b,d,e=m(-cos(outer([{L(f)},{L(g)},{L(h)}],z.view('d'))),1)\n"
                  f'return argmax([abs(m(z[::2]**2))-{L(a)},b-{L(b)},-m(cos({L(j)}*abs(z))){bias},d,e,{L(d)}])')


def search(y,h,ms):
    r = abs(h.view(complex))
    scale = r.mean(1)
    h /= scale[:,None]
    ms /= scale**2
    r /= scale[:,None]
    grids = [np.arange(38,56)/10,np.arange(88,106)/10,np.arange(180,205)/10,
             np.arange(35,46)/10,np.arange(1,6)/10,np.arange(1,36)/100,
             np.arange(0,24,2)/100,np.arange(5,21)/100]
    co = {v:-np.cos(v*h).mean(1) for group in grids[:3] for v in group}
    gate = {v:-np.cos(v*r).mean(1) for v in grids[3]}
    def score(t):
        f,g,k,j,a,b,c,d = t
        z = np.array([ms-a,co[f]-b,gate[j]-c,co[g],co[k],np.full(len(ms),d)])
        return int((z.argmax(0)==y).sum())
    runs, count = [],0
    for p in [[5,10,19,4,.2,.2,0,.1],[4.4,10,19,4,.2,.1,0,.2],[5,9,19,4.1,.3,.2,0,.2]]:
        for _ in range(3):
            for j in (7,4,5,0,3,6,1,2):
                tests = [p[:j]+[v]+p[j+1:] for v in grids[j]]
                tests = [v for v in tests if len(emit(v))<=256]
                count += len(tests)
                p = max(tests,key=lambda u:(score(u),-len(emit(u))))
        runs.append(dict(code=emit(p),fit_hits=score(p)))
    top = max(runs,key=lambda u:u['fit_hits'])
    print(top)
    export('folded',top['code'])
    validate('fold_dev',['sinc','folded'],'sinc')
    finish('fold_fit.json',dict(runs=runs,tests=count))


if __name__=='__main__':
    search(*table('fit',features))
