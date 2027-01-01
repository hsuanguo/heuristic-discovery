from probe import *
from switches import xy
from variation import *
def check(item):
    u,d,y,f,_=item
    X,z=xy(u,y,m);clean=f[m-1:]
    R=norm(z-clean)/np.sqrt(L)
    out={'truth':R}
    a=list(path(X,z,2.,128,tolerance=.00005))
    low=0.;high=math.inf
    for t in a:
        q=t.step
        assert q.rms_lower>=low-1e-8 and t.upper<=high+1e-8 and q.rms_lower<=t.upper+1e-8
        low=q.rms_lower;high=t.upper
        assert (norm(z-clean)**2-norm(q.output-clean)**2)>=q.gain_lower-1e-7
        assert low<=R+1.e-8
    for k in [4,8,16,32,64,128]:
        t=a[min(k,len(a)-1)]
        out['lower'+str(k)]=t.step.rms_lower
        out['hit'+str(k)]=int(t.step.rms_lower>.05)
        out['gap'+str(k)]=t.upper-t.step.rms_lower
        out['atoms'+str(k)]=t.atoms
        out['gain'+str(k)]=20*math.log10(R/(norm(t.step.output-clean)/np.sqrt(L)))
    return out
if __name__=='__main__':
    id=sys.argv[1];plan=read(D/(id+'.plan.json'));groups=plan['groups']
    rows=[check(r) for r in load(read(D/(id+'.seed.json'))['seed'],groups)]
    out={k:float(np.mean([r[k] for r in rows])) for k in rows[0]}
    output(id,{'metrics':out,'groups':groups},rows)
