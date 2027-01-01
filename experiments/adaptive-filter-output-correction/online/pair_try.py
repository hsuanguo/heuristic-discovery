from probe import *
from stack import *
def panel(u,d,y,f):
    offset=len(u)-n
    g=(f-y)[-L:]
    s={'truth':norm(g)/np.sqrt(L)}
    level=weights(8)
    rs=rho_set(u[-n:],.15*level)
    for b in [96,128,192,256]:
        for pair in [False,True]:
            for c in [0.,1.]:
                name=('p' if pair else 's')+str(b)+('dec' if c else '')
                w=np.exp(-np.arange(b)*c/70.)
                w=w if c==0 else .125+.875*w
                costs=.85*level/(n//b if not pair else (n//b)**2)
                # Paired diagnostic uses first and middle blocks only, with the cost of ALL grid pairs.
                # Include phase-2 origin even when the grid does not hit the halfway point, overall <=2 floor(n/b).
                starts=[(offset,offset+n//2)] if pair else [(offset,),(offset+n//2,)]
                vals=[]
                for ticks in starts:
                    z,e=extract(u,d-y,ticks,b,m,[1,-1],offset+m-1)
                    base=prepared(z,e,sum(rs)/2,m,w)
                    a=evaluate(base,e,w,rs,costs,m,exact=True)
                    vals.append(a)
                val=np.array(vals)
                for i,key in enumerate(['tri','cheap','dual']):s[key+name]=norm(val[:,i])/np.sqrt(L)
                s['hit'+name]=int(s['dual'+name]>.05)
                s['early'+name]=int(s['cheap'+name]>.05)
                s['gap'+name]=float(np.max(val[:,4]-val[:,3]))
    return s
if __name__=='__main__':
    id=sys.argv[1];plan=read(D/(id+'.plan.json'));groups=plan['groups']
    a=subprocess.check_output(['node','context.mjs',read(D/(id+'.seed.json'))['seed'],str(groups)],cwd=HERE)
    data=np.frombuffer(a,dtype='<f8').reshape(groups,4,n+1024)
    rows=[panel(*r) for r in data]
    out={k:float(np.mean([r[k] for r in rows])) for k in rows[0]}
    output(id,{'metrics':out,'groups':groups},rows)
