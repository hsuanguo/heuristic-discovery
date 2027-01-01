"""UE and deterministic grid LS for Fig. 2 and 6. No SNR or truth arguments."""
from pathlib import Path
import numpy as np,ctypes as c
from functools import lru_cache
p=Path(__file__).parent.resolve()
grid=c.CDLL(str(p/'grid.so'))
grid.run.argtypes=[c.c_int]*4+[c.c_void_p]*3
grid.run.restype=None
t=np.linspace(-1,1,10)
UNIT=2*np.pi/10/(t[1]-t[0]) # original location units per DFT bin
@lru_cache(None)
def Q(n):
    # columns invariant under reversal-conjugation
    a=n//2
    q=np.zeros((n,n),complex)
    q[:a,:a]=q[-a:,:a][::-1]=np.eye(a)/np.sqrt(2)
    q[:a,-a:]=1j*np.eye(a)/np.sqrt(2)
    q[-a:,-a:]=-1j*np.eye(a)[::-1]/np.sqrt(2)
    if n%2:q[a,a]=1
    return q
def unitary(y,m=6,step=2/9,wrapped=False):
    # Real unitary ESPRIT. Hfb=[H, J conj(H) J]. Multiplication by
    # Q(2k) replaces the right two blocks by the real/imag parts of Q^H H
    # up to a common scale and column signs.
    h=np.lib.stride_tricks.sliding_window_view(y,m,axis=1).swapaxes(1,2)
    a=Q(m).conj().T@h
    b=a.real@a.real.swapaxes(1,2)+a.imag@a.imag.swapaxes(1,2)
    u=np.linalg.eigh(b)[1][:,:,-2:]
    k=Q(m-1).conj().T@Q(m)[1:]
    l=k.real@u;r=k.imag@u
    phi=np.linalg.pinv(l)@r
    lam=np.linalg.eigvals(phi)
    ans=2*np.arctan(lam.real)/step
    ans[np.abs(lam.imag)>1e-7]=np.nan # non-real modes are unresolved
    return np.sort(ans,axis=1)
@lru_cache(None)
def op(r):
    k=np.arange(-5*r//9,5*r//9+1)
    return np.exp(-1j*t[:,None]*(UNIT/r)*k)/np.sqrt(10)
def estimate(y,r=288,orig=False):
    a=y/np.linalg.norm(y,axis=1,keepdims=True)
    if orig:
        assert r%16==0
        v=np.fft.fft(a,10*r,axis=1)*np.exp(1j*9*np.pi*np.arange(10*r)/(10*r))/np.sqrt(10)
    else:
        assert r%9==0
        v=a@op(r)
    x=np.ascontiguousarray(v.real);z=np.ascontiguousarray(v.imag);out=np.empty((len(y),6))
    grid.run(int(not orig),len(y),r,x.shape[1],x.ctypes.data,z.ctypes.data,out.ctypes.data)
    if orig:out=(out+5)%10-5
    return out.reshape(-1,3,2)*UNIT
