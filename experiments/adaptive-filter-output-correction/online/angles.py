from probe import *
from direction import *
if __name__=='__main__':
    id=sys.argv[1];plan=read(D/(id+'.plan.json'));groups=plan['groups']
    rows=[]
    for u,d,y,f,prior in load(read(D/(id+'.seed.json'))['seed'],groups):
        e=d-y;g=f-y
        level=weights(8)
        rs=rho_set(u,.15*level)
        rec={'rhoWidth':rs[1]-rs[0],'rhoMiss':int(not rs[0]<=.6<=rs[1])}
        for b in [96,128,192,256,384,512,1024]:
            if n%b:continue
            vals=[]
            for j,(s,sig) in enumerate(pieces(u,e,b,m)):
                v=angle_try(s,sig,m,.85*level*b/n,rs,full=b<=256)
                known=angle_try(s,sig,m,.85*level*b/n,(.6,.6))
                vals.append([*v,known[0],known[-1]])
            z=np.asarray(vals)
            for k,h in [(0,'simple'),(1,'tight'),(2,'check'),(5,'rhoKnown')]:
                rec[h+str(b)]=norm(z[:,k])/np.sqrt(L)
            rec['peak'+str(b)]=float(z[:,4].max())
            rec['crit'+str(b)]=float(z[:,3].min())
            rec['any'+str(b)]=int((z[:,0]>0).any())
            rec['pass'+str(b)]=int(rec['tight'+str(b)]>.05)
        rows.append(rec)
    out={k:float(np.mean([r[k] for r in rows])) for k in rows[0]}
    output(id,{'metrics':out,'groups':groups},rows)
