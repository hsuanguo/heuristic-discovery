"""Small, independent NumPy reference. Uses direct FFT grid, no SciPy/C++.
Returns two frequencies in units of sampling rate/N.
"""
import numpy as np

def soft(y, R=192,wide=False):
    y=np.asarray(y,complex)
    if y.ndim!=1 or y.size<8 or R<16 or R%2 or not np.isfinite(y).all() or np.linalg.norm(y)==0:
        raise ValueError('finite 1-D complex data (N>=8), nonzero energy and even R>=16 required')
    n=len(y)
    y=y/np.linalg.norm(y)
    def z(grid,k):
        return np.fft.fft(y,grid*n)[k%(grid*n)]*np.exp(1j*np.pi*(n-1)*k/(grid*n))/np.sqrt(n)
    def stats(a,b,d):
        rho=np.sinc(d)/np.sinc(d/n)
        g=1-rho**2
        p1=np.abs((a-rho*b)/g)**2
        p2=np.abs((b-rho*a)/g)**2
        e=1-.5*(np.abs(a+b)**2/(1+rho)+np.abs(a-b)**2/(1-rho))
        return np.maximum(e,1e-14),g,p1,p2
    k=np.arange(16*n)
    v=z(16,np.arange(16*n+16))
    j=np.arange(1,17)[:,None]
    r=stats(v[k],v[k+j],j/16)[0]
    a,b=np.unravel_index(r.argmin(),r.shape)
    anchor=np.floor(b+(a+1)/2+.5)/16
    # Modulate so that anchor is grid zero, even if R is not a multiple of 16.
    y=y*np.exp(-2j*np.pi*anchor*(np.arange(n)-(n-1)*.5)/n)
    l=np.arange(-2*R,2*R+1)
    z0=z(R,l)
    j=np.arange(1,R+1)[:,None]
    i=np.arange(-3*R//2,3*R//2+1)-j//2
    e,g,p1,p2=stats(z0[i+2*R],z0[i+j+2*R],j/R)
    h=p1+p2+4*e/((n-2)*g)
    q=np.maximum(1-( (p1-p2)/h )**2,1e-15)
    penalty=q+1/64 if wide else q*(1+(.24/q)**8)
    w=(e.min()/e)**(n-2)/(g*h*h*penalty)
    w[-1]*=.5
    return (anchor+np.array([(w*i).sum(),(w*(i+j)).sum()])/(w.sum()*R))%n
