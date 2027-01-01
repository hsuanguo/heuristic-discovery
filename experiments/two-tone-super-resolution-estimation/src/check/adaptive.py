"""Profile-4. Input (B,10) or (10,) IQ only. Frequencies in location units."""
from pathlib import Path
import ctypes as c
import numpy as np
p=Path(__file__).resolve().parent
t=np.linspace(-1,1,10)
pso=c.CDLL(str(p/'profile.so'))
pso.profile.argtypes=[c.c_int,c.c_void_p,c.c_int,c.c_void_p,c.c_void_p]
pso.profile.restype=None
def profile(y,m=96):
    Y=np.ascontiguousarray(y/np.linalg.norm(y,axis=1,keepdims=True),np.complex128)
    z=np.empty((len(y),7))
    v=np.empty((len(y),m+1,7))
    pso.profile(len(y),Y.ctypes.data,m,z.ctypes.data,v.ctypes.data)
    return z,v
