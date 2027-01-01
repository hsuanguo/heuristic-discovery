"""Independently evaluate F on the actual unnormalized latent states in the data."""
from bound import *
import summarize
def getfeatures(job):
    k,s,n,K=job
    y,v=drawpair(s,n,k)
    _,f,b,t0,sig=mix(s,n,*summarize.spans[k],115)
    aa=v[:,2]+1j*v[:,3];bb=v[:,4]+1j*v[:,5]
    yhat=.5*(aa-bb)[:,None]*np.exp(1j*f[:,0,None]*t)+.5*(aa+bb)[:,None]*np.exp(1j*f[:,1,None]*t)
    u=np.diff(f).ravel()**2/np.maximum(.002,np.max(abs(y-yhat*np.linalg.norm(y,axis=1,keepdims=True)),axis=1))
    d=np.diff(f).ravel();st=abs(np.sin(t0))
    return ( .18*(u>1)+.22*(u>4)+.21*(u>16)+.09*(d>.2)-.14*(st<.25)
            + .08*(u>.5)+.08*(u>1)+.08*(u>2)-.05*(u>8)-.19*(u>16)
            - .1*((st<=.5)&(u>.5)&(u<=8))+.1*((st<.25)&(u>16))+.05*((b<3)&(u<=8)))
if __name__=='__main__':
    z=np.load('out/bound.npz')
    a=np.array([getfeatures(job) for job in z['jobs']])
    x=z['records'][:,:,4]
    for arr in [a,x,x-a]:
        ds=[arr[z['jobs'][:,0]==k].ravel() for k in range(3)]
        print('mean, SE',summarize.W@np.array([d.mean() for d in ds]),np.linalg.norm([w*d.std()/np.sqrt(len(d)) for w,d in zip(summarize.W,ds)]))
    print('expectation',summarize.C)
