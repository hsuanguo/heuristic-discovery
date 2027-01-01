import numpy as np
from cloud import batch
def build(z,o):
    E,C,S,H,Q,K,P=z.T
    a,b,c=o.transpose(1,0,2)
    log=lambda x:np.log(np.maximum(1e-10,x))
    u=.5*log(E/5e-5)
    F=np.column_stack([np.ones(len(z)),u,np.clip(u,-1,1)*2,log(Q)*.25,log(H),log(S/.25),P,
        a[:,5],log(a[:,1]/.25),log((a[:,2]+a[:,3])/(a[:,1]+1e-8)),abs(a[:,4]),log(b[:,6]/a[:,6])*.5,
        log(c[:,6]/a[:,6])*.25,log(b[:,1]/a[:,1]),b[:,5],log(b[:,2]/(b[:,1]+1e-8)),log(a[:,13]),
        abs(a[:,7]-a[:,0])/(a[:,2]+1e-7),log(b[:,8]/a[:,8]),np.maximum(u,0)])
    F=np.nan_to_num(np.clip(F,-5,5))
    A=a[:,7:9];B=b[:,7:9];M=z[:,1:3]
    cm=np.stack([A,B,M,c[:,:2],a[:,:2]],axis=1)
    return F,cm
def predict(F,cm,W):
    u=F@W;w=np.exp(u-u.max(1)[:,None]);w/=w.sum(1)[:,None]
    return np.einsum('ij,ijk->ik',w,cm[:,:w.shape[1]])
def loc(P):return np.clip(np.stack([P[...,0]-P[...,1],P[...,0]+P[...,1]],axis=-1),-np.pi/2,np.pi/2)
from pathlib import Path
vote=np.loadtxt(Path(__file__).with_name('vote.txt'))
vote=np.column_stack([vote,np.zeros(len(vote))])
def scores(y):
    z,o=batch(y,192)
    F,cm=build(z,o)
    out=loc(predict(F,cm,vote))
    return out,loc(cm[:,0]),loc(cm[:,1]),loc(cm[:,2]),loc(o[:,1,:2])
def estimate(y):
    y=np.asarray(y,np.complex128)
    single=y.ndim==1
    if single:y=y[None,:]
    if y.ndim!=2 or y.shape[1]!=10 or not len(y) or not np.isfinite(y).all() or np.any(np.max(np.abs(y),axis=1)==0):
        raise ValueError('Expected nonzero finite records with ten samples')
    out=scores(y)[0]
    return out[0] if single else out
