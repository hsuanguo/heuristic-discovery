from probe import *
from history import *
def item(data):
    u,d,y,f=data
    e=d-y
    r={'truth':norm((f-y)[-L:])/np.sqrt(L)}
    for h in (1,3):
        events=align(u[:-n],d[:-n],y[:-n],history=h)
        r['found'+str(h)]=len(events)
        for B,style,decay in [(128,'raw',0.),(192,'raw',90.),(240,'raw',80.),(192,'low',100.),(128,'low',70.),(192,'pre',90.)]:
            plan=prepare(events,n,m,B,style,decay=decay,weight=.4)
            a=check(u[-n:],e[-n:],u[-n-1],plan,m,8)
            key=f'{h}-{B}-{style}'
            r[key]=a
            r['pass'+key]=int(a>.05)
    return r
if __name__=='__main__':
    id=sys.argv[1];plan=read(D/(id+'.plan.json'));groups=plan['groups']
    out={};rows=[]
    for which in ('motion','jitter'):
        a=subprocess.check_output(['node','history_io.mjs',read(D/(id+'.seed.json'))['seed'],str(groups),which],cwd=HERE)
        data=np.frombuffer(a,dtype='<f8').reshape(groups,4,n*5)
        v=[item(r) for r in data]
        out.update({which+k:float(np.mean([r[k] for r in v])) for k in v[0]})
        rows.append(v)
    output(id,{'metrics':out,'groups':groups},list(zip(*rows)))
