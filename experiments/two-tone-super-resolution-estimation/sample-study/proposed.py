"""Blind IQ estimates, in cycles per sample. No gap, center or noise sample passed."""
from bench import ROOT,ct,estimate as old_estimate,synth,ProcessPoolExecutor,np,os
arc=ct.CDLL(str(ROOT/'arc.so'))
arc.predict.argtypes=[ct.c_int]*2+[ct.c_void_p]*4+[ct.c_int]
arc.predict.restype=None
def predict(y):
    """Return paired old and new predictions (batch,2,2) and internal diagnostics."""
    y=np.asarray(y,dtype=np.complex128)
    if y.ndim!=2 or y.shape[1]<8 or not np.isfinite(y).all():
        raise ValueError('expected a finite matrix with at least eight samples per record')
    norm=np.linalg.norm(y,axis=1,keepdims=True)
    if not np.all(norm>0):
        raise ValueError('zero waveform')
    x=np.ascontiguousarray(y/norm)
    base=old_estimate(y)[:,-1].copy()
    a=np.empty_like(base)
    diag=np.zeros((len(y),8))
    arc.predict(*x.shape,x.ctypes.data,base.ctypes.data,a.ctypes.data,diag.ctypes.data,12)
    return np.stack([base,a],axis=1),diag
def estimate(y):
    return predict(y)[0][:,1]
