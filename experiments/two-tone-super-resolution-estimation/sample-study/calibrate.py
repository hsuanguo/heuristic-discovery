"""Additional prior: weak amplitude in the raw complex samples is exactly one."""
from pathlib import Path
import ctypes as ct
import numpy as np
from scipy.stats import qmc,norm
lib=ct.CDLL(str(Path(__file__).resolve().parent/'calibrated.so'))
lib.full.argtypes=[ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_void_p]
lib.full.restype=None
def nodes():
    a=norm.ppf(qmc.Sobol(5,scramble=True,seed=7136).random_base2(9))
    return np.ascontiguousarray(np.column_stack((a,.5*np.sum(a*a,axis=1))))
_nodes=nodes()
def estimate(y):
    """Matrix of complex samples in raw units; sorted frequencies, cycles/sample."""
    y=np.ascontiguousarray(y,dtype=np.complex128)
    if y.ndim!=2 or y.shape[1]<8 or not np.isfinite(y).all() or np.any(np.max(abs(y),axis=1)==0):
        raise ValueError('expected a finite matrix of nonzero records')
    out=np.empty((len(y),2))
    lib.full(*y.shape,y.ctypes.data,_nodes.ctypes.data,len(_nodes),out.ctypes.data)
    return out
