from probe import *
from bridge import *
if __name__=='__main__':
    id=sys.argv[1];plan=read(D/(id+'.plan.json'));groups=plan['groups']
    a=subprocess.check_output(['node','context.mjs',read(D/(id+'.seed.json'))['seed'],str(groups)],cwd=HERE)
    data=np.frombuffer(a,dtype='<f8').reshape(groups,4,n+1024)
    rows=[]
    for u,d,y,f in data:
        g=(f-y)[-L:]
        r={'truth':norm(g)/np.sqrt(L)}
        for b in [64,96,128,192,256]:
            if n%b:continue
            for style in ['raw','pre','low']:
                out=panel(u,d,y,b,style=style,exact=True)
                for j,prefix in enumerate(['triangle','closed','dual']):
                    r[prefix+style+str(b)]=norm(out[:,j])/np.sqrt(L)
                r['pass'+style+str(b)]=int(r['dual'+style+str(b)]>.05)
                r['cheap'+style+str(b)]=int(r['closed'+style+str(b)]>.05)
                assert r['dual'+style+str(b)]<=r['truth']+1.e-8
        rows.append(r)
    out={k:float(np.mean([r[k] for r in rows])) for k in rows[0]}
    output(id,{'metrics':out,'groups':groups},rows)
