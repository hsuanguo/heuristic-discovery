from adaptive import *
dll=c.CDLL(str(p/'previous.so'))
dll.integral.argtypes=[c.c_int,c.c_void_p,c.c_int,c.c_void_p,c.c_void_p,c.c_void_p]
dll.integral.restype=None
def raw(y,m=160):
    Y=np.ascontiguousarray(y/np.linalg.norm(y,axis=1,keepdims=True),np.complex128)
    z,v=profile(y,m)
    o=np.zeros((len(y),5,14))
    dll.integral(len(y),Y.ctypes.data,m,z.ctypes.data,v.ctypes.data,o.ctypes.data)
    assert np.isfinite(o).all()
    return z,o
def batch(y,m=160):
    return tuple(map(np.concatenate,zip(*(raw(y[i:i+256],m) for i in range(0,len(y),256)))))
def pairs(v):
    c,s=v[...,0],v[...,1]
    return np.clip(np.stack([c-s,c+s],axis=-1),-np.pi/2,np.pi/2)
def estimate(y,diagnostics=False):
    """Primary decision. Requires no data file or weights. Optional return of all ablations."""
    y=np.asarray(y,np.complex128)
    single=y.ndim==1
    if single:y=y[None,:]
    if y.ndim!=2 or y.shape[1]!=10 or not len(y) or not np.isfinite(y).all() or np.any(np.max(np.abs(y),axis=1)==0):
        raise ValueError('Expected nonzero finite records with ten samples')
    z,o=batch(y,160)
    ans=pairs(o[:,:,7:9])
    if diagnostics:return ans,o[:,1,13]==0
    return ans[0,1] if single else ans[:,1]
