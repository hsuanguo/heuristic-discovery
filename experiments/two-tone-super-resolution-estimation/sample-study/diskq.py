"""Adaptive Sobol integration of local candidate amplitudes and frequencies.
Build with make all mc.so after placing beside arc.cpp, fit.cpp, bench.py, proposed.py.
No absolute gain, frequency range, or true gap or nuisance metadata as inputs.
"""
from proposed import predict,ct,ROOT,np
from scipy.stats import qmc
from scipy.special import ndtri
mc=ct.CDLL(str(ROOT/'mc.so'))
mc.mc.argtypes=[ct.c_int]*2+[ct.c_void_p]*4+[ct.c_int,ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_double]
mc.mc.restype=None
def _samples():
    v=ndtri(qmc.Sobol(6,scramble=True,seed=2113).random_base2(11))
    return np.ascontiguousarray(np.column_stack([v,np.exp(.5*(v*v).sum(1))]),dtype=np.float64)
nodes=_samples()

def refine(y,stages,diagnostics):
    N=y.shape[1]
    old,coverage=stages[:,0],stages[:,1]
    uncertainty=diagnostics[:,2]/np.maximum(np.diff(coverage).ravel()*N,1e-16)
    use=(uncertainty>=.14)|(diagnostics[:,7]==0)
    # A data-dependent gap weighting, chosen on simulated development signals.
    level=np.clip(np.rint(2+2*np.log2(.5+uncertainty)),0,6)
    ans=coverage.copy()
    for k,power in enumerate((2.5,3.,3.5,4.,5.,6.,7.)):
        sel=use&(level==k)
        if not sel.any(): continue
        x=np.ascontiguousarray(y[sel],dtype=np.complex128)
        x/=np.linalg.norm(x,axis=1,keepdims=True)
        g=np.ascontiguousarray(old[sel],dtype=np.float64)
        z=np.ascontiguousarray(coverage[sel],dtype=np.float64)
        diag=np.zeros(len(x))
        opts=np.array([power,.85])
        mc.mc(*x.shape,x.ctypes.data,g.ctypes.data,z.ctypes.data,diag.ctypes.data,len(nodes),nodes.ctypes.data,1,opts.ctypes.data,.72)
        ans[sel]=z
    return ans
def estimate(y):
    return refine(y,*predict(y))
