"""UE and deterministic grid LS for Fig. 2 and 6. No SNR or truth arguments."""
from pathlib import Path
import numpy as np,ctypes as c
from functools import lru_cache
p=Path(__file__).parent.resolve()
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
