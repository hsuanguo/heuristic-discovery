"""Drop FFT entirely and explore the 154-byte scale as a secondary budget."""
from common import np, source, literal as L, table, export, finish, validate


def signal(x,y):
    v = np.exp(2j*np.diff(np.angle(x)))
    r = abs(x)
    r /= r.mean(1,keepdims=True)
    return y,abs(v.mean(1)),abs((v*v).mean(1)),np.tile(r,(1,256//x.shape[1]))


def small(w):
    fn,a,b,c,t = w
    return source('m=mean;r=abs(x);v=exp(2j*diff(angle(x)))\n'
                  f'return argmax([abs(m(v)),abs(m(v*v)),*m({fn}(outer([{L(a)},{L(b)},{L(c)}],r/m(r))),1),{L(t)}])')


def tiny(y,p,q,r):
    freq = [np.arange(23,61)/10,np.arange(78,137)/10,np.arange(175,232)/10]
    hits,tests = [],0
    pq = np.maximum(p,q)
    ok = (q>p).astype(int)==y
    def count(w):
        fn,a,b,c,t = w
        s,u,v = (cache[k] for k in [a,b,c])
        peak = np.maximum(np.maximum(s,u),np.maximum(v,t))
        correct = ((pq>=peak)&ok) | ((peak>pq)&(((y==2)&(s==peak))|
                   ((y==3)&(u==peak))|((y==4)&(v==peak))|((y==5)&(peak==t))))
        return int(correct.sum())
    for fn in ('-sin','-cos','sin','cos'):
        cache = {k:(-1 if fn[0]=='-' else 1)*getattr(np,fn[-3:])(r*k).mean(1)
                 for grid in freq for k in grid}
        for start in [(4,10,20),(3.6,9,19),(5,11,21),(3,12,22)]:
            w = [fn,*start,.1]
            for _ in range(3):
                for j in (1,2,3,4):
                    grid = freq[j-1] if j!=4 else np.arange(7,31)/100
                    candidates = [w[:j]+[k]+w[j+1:] for k in grid]
                    valid = [v for v in candidates if len(small(v))<=154]
                    tests += len(valid)
                    w = max(valid,key=lambda v:(count(v),-len(small(v))))
            hits.append(dict(fit_hits=count(w),code=small(w)))
    top = max(hits,key=lambda v:(v['fit_hits'],-len(v['code'])))
    print(top)
    export('tiny',top['code'])
    return dict(trials=hits,tests=tests)


def tree(y,p,q,r):
    # Search the complete threshold tree, in reverse order of its decisions.
    tests = 0
    def cut(choices, fallback, yes):
        nonlocal tests
        results = []
        for expr,z,values in choices:
            for t in values:
                test = expr+'<'+L(t)
                pred = np.where(z<t,yes,fallback)
                results.append((int((y==pred).sum()),-len(test),test,pred))
                tests += 1
        return max(results,key=lambda w:w[:2])[2:]
    def sinc_bank(lo,hi):
        for k in np.arange(lo,hi)*.1:
            yield f'm(sinc({L(k)}*r))',np.sinc(k*r).mean(1),np.arange(-23,-1)*.001
    b,high = cut(sinc_bank(59,70),5,4)
    a,qam = cut(sinc_bank(29,38),high,3)
    c,psk = cut([('abs(m(v*v))',q,np.arange(11,41)*.01)],1,2)
    gates = [(f'm(cos({L(k)}*r))',np.cos(k*r).mean(1),np.arange(-35,-14)*.01)
             for k in np.arange(3.7,4.31,.1)]
    g,others = cut(gates,qam,psk)
    u,pred = cut([('-abs(m(v))',-p,-np.arange(2,6)*.1)],others,0)
    code = source('m=mean;r=abs(x);r/=m(r);v=exp(2j*diff(angle(x)))\n'
                  f'return 0 if {u[1:].replace("<-",">")} else 1+({c})if {g} else 3 if {a} else 5-({b})')
    export('lag',code)
    print(code)
    return dict(fit_hits=int((y==pred).sum()),code=code,tests=tests)


if __name__=='__main__':
    data = table('fit',signal)
    result = dict(lag=tree(*data),tiny=tiny(*data))
    validate('compact_dev',['sinc','lag','tiny'],'sinc')
    finish('compact_fit.json',result)
