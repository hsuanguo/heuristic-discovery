from adaptive import *
dll=c.CDLL(str(p/'integral.so'))
dll.integral.argtypes=[c.c_int,c.c_void_p,c.c_int,c.c_void_p,c.c_void_p,c.c_void_p]
dll.integral.restype=None
def raw(y,m=192):
    Y=np.ascontiguousarray(y/np.linalg.norm(y,axis=1,keepdims=True),np.complex128)
    z,v=profile(y,m)
    o=np.zeros((len(y),3,14))
    dll.integral(len(y),Y.ctypes.data,m,z.ctypes.data,v.ctypes.data,o.ctypes.data)
    assert np.isfinite(o).all()
    return z,o
def batch(y,m=192):
    return tuple(map(np.concatenate,zip(*(raw(y[i:i+256],m) for i in range(0,len(y),256)))))
