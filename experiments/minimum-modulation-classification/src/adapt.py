"""Joint PSK/QAM tree search under the literal source budget. Tune on fit only."""
from common import np, source, literal as L, export, finish, validate, table
from combine import signal


def raw(x,y):
    y,p,q,r = signal(x,y)
    return y,p,q,r,np.full(len(x),x.shape[1])


def pairs(r, y):
    # Advanced condition only if its utility exceeds a shorter expression.
    def front(options):
        best = []
        for row in sorted(options,key=lambda t:(len(t[0]),-t[1])):
            if not best or row[1]>best[-1][1]:
                best.append(row)
        return best

    opts = [[],[]]
    for j in range(2):
        for k in np.arange(2.7,4.02,.05)+j*3:
            k = round(k,2)
            s = np.sin(np.pi*k*r)
            for expr, values, unit in [
                    (f'm(sinc({L(k)}*r))', np.sinc(k*r),.0005),
                    (f'm(sin({L(k)}*pi*r))',s,.005),
                    *[(f'm(sin({L(round(np.pi*k,1))}*r)/(r+{L(c)}))',
                       np.sin(round(np.pi*k,1)*r)/(r+c),.005) for c in (.1,.3,.6)]]:
                z = values.mean(1)
                for t in range(-40,1):
                    cut = L(t*unit)
                    a = z<t*unit
                    if j:
                        score = int((a & (y==4)).sum() - (a & (y==5)).sum())
                    else:
                        score = int((a & (y==3)).sum()-.65*(a & (y>3)).sum())
                    opts[j].append((expr+'<'+cut,score,a))
    choices = []
    for a,_,ia in front(opts[0]):
        for b,_,ib in front(opts[1]):
            pred = np.where(ia,3,5-ib)
            choices.append((f'3 if {a} else 5-({b})',int((pred==y).sum()),pred))
    return front(choices)


def projections(r):
    # Signed skew and dispersion, low-ring deficit and bounded transforms.
    s = r.std(1)
    for expr, z, grid in [
            ('std(r*r)', (r*r).std(1), np.arange(1.8,4.31,.1)),
            ('m(r**4)', (r**4).mean(1), np.arange(2.5,8.1,.2)),
            ('std(r**1.5)', (r**1.5).std(1),np.arange(1.3,2.3,.05))]:
        for c in grid:
            yield expr+'-'+L(c)+'*std(r)', z-c*s
    for c in np.arange(.4,1.1,.025):
        yield 'm(r<'+L(c)+')', (r<c).mean(1)
        yield 'std(abs(r-'+L(c)+'))', abs(r-c).std(1)
    for w in range(2,10):
        for fn in ['sin','cos']:
            yield f'm({fn}({w}*r))',getattr(np,fn)(w*r).mean(1)
    for c in np.arange(.1,1.71,.1):
        yield 'std(r*r-'+L(c)+'*r)', (r*r-c*r).std(1)


def gate_front(r,y,correct,baseline):
    delta = correct.astype(int)-baseline.astype(int)
    winners = {}
    tests = 0
    for expr,z in projections(r):
        # Test every thousandth inside the overlap. Keep short cutoffs as well.
        a = np.rint(z*1e6)/1000
        lo,hi = np.quantile(a,[.25,.92]).astype(int)
        t = np.arange(lo,hi+1)
        gain = np.bincount(np.clip(np.floor(a).astype(int)-lo+1,0,len(t)),
                           weights=delta,minlength=len(t)+1).cumsum()[:-1]
        for op,g in [('<',gain),('>',delta.sum()-gain)]:
            tests += t.size
            for factor in (1,10,100):
                idx = np.nonzero(t%factor==0)[0]
                if not len(idx):
                    continue
                j = idx[g[idx].argmax()]
                gate = expr+op+L(t[j]*.001)
                if len(gate) not in winners or g[j]>winners[len(gate)][0]:
                    winners[len(gate)] = (int(g[j]),gate)
    return winners,tests


def build(use_mean, adaptive, y,p,q,r,n):
    if use_mean:
        u = r.mean(1)
        r = r/u[:,None]
        p,q = p/u**2,q/u**2
    high = y>=3
    opts = pairs(r[high],y[high])
    if adaptive:
        p,q = p*np.sqrt(n),q*np.sqrt(n)
    threshold = 6 if adaptive else .5
    if adaptive and use_mean:
        threshold = 6.5
    selected = p<=threshold
    possible = np.arange(28,46)/10 if adaptive else np.arange(21,40)*.01
    perf = ((np.where(q[:,None]<possible,2,1)==y[:,None])&selected[:,None]).sum(0)
    v = possible[perf.argmax()]
    good = (np.where(q<v,2,1)==y)&selected
    head = ('m=mean;r=abs(x);r/='+('m(r)' if use_mean else 'sqrt(m(r*r))')+'\n'
            'h=lambda k:abs(fft.fft(exp(k*angle(x))*r*r,512)).max()/len(x)'+('**.5' if adaptive else '')+'\n'
            f'return 0 if h(2j)>{L(threshold)} else 1+(h(4j)<{L(v)})if ')
    base = np.zeros(len(y),bool)
    base[high] = opts[-1][2]==y[high]
    candidates,tests = gate_front(r,y,good,base&selected)
    records = []
    for gain,gate in candidates.values():
        mask = eval(gate,dict(r=r,m=lambda a:a.mean(1),std=lambda a:a.std(1),sin=np.sin,cos=np.cos))
        for tail,_,pred in opts:
            code = source(head+gate+' else '+tail)
            hit = int((good&mask).sum()+((~selected)&(y==0)).sum()+
                      ((pred==y[high])&(~mask[high])&selected[high]).sum())
            if len(code)<=256:
                records.append(dict(size=len(code),fit_hits=hit,code=code))
    best = min(records,key=lambda u:(-u['fit_hits'],u['size']))
    return dict(**best,tests=tests,pairs=[[e,s] for e,s,_ in opts])


def main():
    data = table('fit',raw)
    results = {}
    for use in (0,1):
        for adapt in (0,1):
            name = ('avg' if use else 'rms')+('n' if adapt else 'fix')
            info = build(use,adapt,*data)
            results[name] = info
            print(name,info['fit_hits'],info['code'])
            export(name,info['code'])
    validate('adapt_dev',['sinc',*results],'sinc')
    finish('adapt_fit.json',results)


if __name__=='__main__':
    main()
