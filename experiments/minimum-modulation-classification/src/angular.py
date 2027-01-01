"""Join a signed radial probe with a fourth angular harmonic using a shared FFT."""
from common import np, source, literal as L, export, finish, validate, table
from combine import signal


def prep(x,y):
    y,p,q,r = signal(x,y)
    s = r.mean(1)
    r /= s[:,None]
    gate = np.cos(4*r).mean(1)<-.22
    first = np.sinc(3.3*r).mean(1)<-.015
    mask = (y>=4)&(p<=.5*s*s)&~gate&~first
    phase = np.zeros((mask.sum(),256),complex)
    phase[:,:x.shape[1]] = np.exp(4j*np.angle(x[mask]))
    return y[mask],r[mask],phase,np.full(mask.sum(),x.shape[1])


def compact(cond):
    return source('m=mean;r=abs(x);r/=m(r)\n'
                  'h=lambda k,v:abs(fft.fft(exp(k*angle(x))*v,512)).max()/len(x)\n'
                  'return 0 if h(2j,r*r)>.5 else 1+(h(4j,r*r)<.32)if m(cos(4*r))<-.22 '
                  f'else 3 if m(sinc(3.3*r))<-.015 else 5-({cond})')


def search(y,r,u,n):
    def peak(w):
        return abs(np.fft.fft(u*w,512)).max(1)/n
    leaders = {}
    tests = 0
    def test(name,expr,z):
        nonlocal tests
        # 0..1 in hundredths. Correct for the strict greater-than boundary.
        cuts = np.arange(1,101)*.01
        score = ((z[:,None]>cuts)==(y==4)[:,None]).sum(0)
        tests += cuts.size
        for idx in [score.argmax(),9+10*score[9::10].argmax()]:
            code = compact(expr+'>'+L(cuts[idx]))
            if len(code)<=256 and (name not in leaders or leaders[name]['fit_hits']<score[idx]):
                leaders[name] = dict(fit_hits=int(score[idx]),code=code)
    for k in np.arange(17,22,.25):
        s,c = np.sin(k*r),np.cos(k*r)
        for fn,w in [('sin',s),('cos',c)]:
            form = f'{fn}({L(k)}*r)'
            a = peak(w)
            test('pure',f'h(4j,{form})',a)
            for alpha in (.5,1,1.5,2):
                weight = '' if alpha==1 else L(alpha)+'*'
                test('joint',f'h(4j,t:={form})-{weight}m(t)',a-alpha*w.mean(1))
            test('shift',f'h(4j,r+{form})',peak(r+w))
    for name,result in leaders.items():
        print(name,result)
        export(name,result['code'])
    validate('angular_dev',['sinc',*leaders],'sinc')
    finish('angular_fit.json',dict(leaders=leaders,tests=tests,n=len(n)))


if __name__=='__main__':
    search(*table('fit',prep))
