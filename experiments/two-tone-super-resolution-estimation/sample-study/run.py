from proposed import predict, np, ProcessPoolExecutor
import diskq
from bench import synth
def test(i):
 r=np.random.default_rng(2210030000+i)
 g=np.random.default_rng(2210090000+i)
 N=55
 counts=np.zeros((2,7),int)
 for j in range(0,5000,512):
    n=min(512,5000-j)
    # Replay the generator through the clean waveform. Check the original disk draw.
    sp=r.bit_generator.state
    y,f,d,b,radius=synth(r,n,N,'200')
    rr=np.random.default_rng()
    rr.bit_generator.state=sp
    for _ in range(3):rr.random(n)
    amps=np.exp(2j*np.pi*rr.random((n,2)));amps[np.arange(n),rr.integers(0,2,n)]*=b
    clean=sum(amps[:,k,None]*np.exp(2j*np.pi*f[:,k,None]*np.arange(N)) for k in (0,1))
    assert np.allclose(y,clean+radius[:,None]*np.sqrt(rr.random(y.shape))*np.exp(2j*np.pi*rr.random(y.shape)),atol=1.e-10,rtol=0)
    # Disk E|n|^2 = radius^2/2. Gaussian Re/Im SD = radius/2.
    for row,z in enumerate((y,clean+radius[:,None]*.5*(g.normal(size=y.shape)+1j*g.normal(size=y.shape)))):
       # Full 28 x 28 Hankel, forward-backward covariance, LS-ESPRIT.
       H=np.lib.stride_tricks.sliding_window_view(z,28,axis=1)
       R=H@H.conj().transpose(0,2,1)
       R+=R[:,::-1,::-1].conj()
       U=np.linalg.eigh(R)[1][:,:,-2:]
       L=U[:,:-1];A=L.conj().transpose(0,2,1)
       est=np.sort(np.angle(np.linalg.eigvals(np.linalg.solve(A@L,A@U[:,1:])))/(2*np.pi),axis=1)
       p,D=predict(z);x=diskq.refine(z,p,D)
       err=np.abs(np.stack([est,p[:,0],p[:,1],x],axis=1)-f[:,None]).max(2)
       counts[row]+=np.r_[(err<.001).sum(0),(err[:,[0,3]]<.0002).sum(0),(err[:,3]<.0001).sum()]
 return counts

if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        values=sum(pool.map(test,range(10)))
    print("noise,trials,esprit100,robust100,coverage100,diskq100,esprit20,diskq20,diskq10")
    for label,v in zip(['disk','gaussian'],values):
        print(label,50000,*v,sep=',')
