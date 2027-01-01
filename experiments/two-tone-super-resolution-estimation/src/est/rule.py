import numpy as np
import bank
def design(z,o):
 E,C,S,H,Q,K,P=z.T
 a,b,c,d,l=o.transpose(1,0,2)
 log=lambda x:np.log(np.maximum(1e-25,x))
 e=.5*log(E/5e-5)
 X=np.column_stack([np.ones(len(z)),e,np.clip(e,-1,1)*2,log(Q)*.25,log(H),P,
        a[:,5],log((a[:,2]+a[:,3])/(a[:,1]+1e-22)),np.log1p(a[:,10]),log(d[:,6]/a[:,6])*.5,
        log(l[:,6]/a[:,6])*.25,log(d[:,1]/a[:,1]),c[:,5],log(c[:,2]/(c[:,1]+1e-22)),
        abs(b[:,4]),abs(c[:,4]),abs(d[:,4]),log(b[:,1]/d[:,1]),log(d[:,8]/b[:,8]),
        log(b[:,8]/b[:,1]),log(c[:,8]/c[:,1]),log(d[:,8]/d[:,1]),np.log1p(a[:,9]),np.log1p(a[:,9])**2*.1,np.maximum(e,0)])
 X=np.nan_to_num(np.clip(X,-5,5))
 cm=np.stack([a[:,7:9],b[:,7:9],c[:,7:9],d[:,7:9],l[:,:2]],axis=1)
 return X,cm
def loc(P):
 return np.clip(np.stack([P[...,0]-P[...,1],P[...,0]+P[...,1]],axis=-1),-np.pi/2,np.pi/2)
def predict(F,cm,W):
    u=F@W;w=np.exp(u-u.max(1)[:,None]);w/=w.sum(1)[:,None]
    return np.einsum('ij,ijk->ik',w,cm)

from pathlib import Path
w=np.loadtxt(Path(__file__).with_name('weights.txt'))
assert w.shape==(25,4)
W=np.column_stack([w,np.zeros(len(w))])
def estimate(y,diagnostics=False):
    """Input: a 10-sample complex record, or a (B,10) batch. No spacing, noise or batch metadata."""
    y=np.asarray(y,np.complex128)
    single=y.ndim==1
    if single:y=y[None,:]
    if y.ndim!=2 or y.shape[1]!=10 or not len(y) or not np.isfinite(y).all() or np.any(np.max(np.abs(y),axis=1)==0):
        raise ValueError('Expected nonzero finite records with ten samples')
    z,o=bank.batch(y,160)
    F,P=design(z,o)
    pred=loc(predict(F,P,W))
    if diagnostics:return pred,loc(P[:,1]),loc(P[:,2]),o[:,0,13]==0
    return pred[0] if single else pred
