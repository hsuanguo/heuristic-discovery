"""Exposed simulation. Diagnostics only: two privileged centers, matched simulations rather than valid randomization tests."""
from probe import *
def designs(z,b,m,mode):
    X=sw(z,m,axis=-1)[...,::-1].copy()
    if mode[0]=='fixed':return X
    if mode[0]=='taper':return X*np.exp(-np.arange(b)/mode[1])[:,None]
    # Linearized NLMS response to one initial error every time, with fixed prewhitening and step schedule.
    delay,mu,a=mode
    R=np.broadcast_to(np.eye(m),(*X.shape[:-2],m,m)).copy()
    Y=X.copy()
    for t in range(b):
        x=X[...,t,:]
        Y[...,t,:]=(x[...,None,:]@R)[...,0,:]
        c=x-(a*X[...,t-1,:] if t else 0.)
        power=np.sum(c*c,axis=-1)+.5
        rate=.03125 if t<delay else mu
        R-=((rate/power)[...,None]*c)[...,None]@((c[...,None,:]@R))
    return Y
def join(z,b,m,mode):
    x=designs(z,b,m,mode)
    return np.concatenate([x[...,0,m-1:,:],-x[...,1,:,:]],axis=-2)
def basis(matrix):
    return np.linalg.qr(matrix,mode='reduced')[0]
def check(seed,g):
    gen=np.random.default_rng(7711)
    b=160;many=512
    a=subprocess.check_output(['node','context.mjs',seed,str(g)],cwd=HERE)
    data=np.frombuffer(a,dtype='<f8').reshape(g,4,n+1024)
    u=data[:,0];e=data[:,1]-data[:,2]
    starts=[1024,1024+n//2]
    z=np.stack([u[:,i-m+1:i+b] for i in starts],axis=1)
    r=np.concatenate([e[:,starts[0]+m-1:starts[0]+b],e[:,starts[1]:starts[1]+b]],axis=1)
    length=np.linalg.norm(r,axis=1)
    other=gen.standard_normal((many,2,b+m-1))
    for j in range(1,b+m-1):other[...,j]=.6*other[...,j-1]+.8*other[...,j]
    rows=[{'R':s/np.sqrt(L)} for s in length]
    modes=[('fixed',),('taper',35),('taper',70),(0,.65,.5),(6,1.,.6),(14,1.,.6),(32,.75,.5),(48,.75,.6),(8,.75,0.),(32,.75,0.)]
    for k,mode in enumerate(modes):
        X=basis(join(z,b,m,mode))
        Y=basis(join(other,b,m,mode))
        agree=np.linalg.norm((r[:,None]@X)[:,0],axis=1)/length
        null=np.linalg.norm(Y.transpose(0,2,1)@r.T,axis=1)/length
        critical=np.max(null,axis=0)
        est=np.sin(np.maximum(0.,np.arccos(critical)-np.arccos(agree))/2)*length/np.sqrt(L)
        for j,t in enumerate(rows):
            t['s'+str(k)]=agree[j];t['n'+str(k)]=critical[j]
            t['b'+str(k)]=est[j];t['a'+str(k)]=int(est[j]>.05)
    return modes,rows
if __name__=='__main__':
    id=sys.argv[1];plan=read(D/(id+'.plan.json'));groups=plan['groups']
    modes,rows=check(read(D/(id+'.seed.json'))['seed'],groups)
    out={k:float(np.mean([r[k] for r in rows])) for k in rows[0]}
    output(id,{'metrics':out,'modes':modes},rows)
