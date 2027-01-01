from probe import *
from folds import *
def trial(u,d,y,f):
    r={'truth':norm((f-y)[-L:])/np.sqrt(L)}
    for b in (64,128,192,256):
        st=64
        rs,segs=generate(u,d,y,b,stride=st)
        for P in (1024,4096):
            for shape,decay,keep in [(1.,0.,None),(2.,45.,None),(2.,75.,None),(0.,0.,2)]:
                if P==4096 and keep:continue
                key=f'{b}-{P}-{int(shape)}-{int(decay)}'
                val=evalfold(rs,segs,P,b,stride=st,shape=shape,decay=decay,keep=keep)
                r[key]=value(val)
                r['hit'+key]=int(r[key]>.05)
                if P==4096:
                    # Equal length intervals whose start times differ by a multiple of b never share rows.
                    best=max(norm([v for j,v in val if j%b==k])/np.sqrt(L) for k in range(0,b,st))
                    r['add'+key]=best
                    r['sum'+key]=int(best>.05)
    return r
if __name__=='__main__':
    id=sys.argv[1];plan=read(D/(id+'.plan.json'));groups=plan['groups']
    a=subprocess.check_output(['node','context.mjs',read(D/(id+'.seed.json'))['seed'],str(groups)],cwd=HERE)
    data=np.frombuffer(a,dtype='<f8').reshape(groups,4,n+1024)
    rows=[trial(*r) for r in data]
    out={k:float(np.mean([r[k] for r in rows])) for k in rows[0]}
    output(id,{'metrics':out,'groups':groups},rows)
