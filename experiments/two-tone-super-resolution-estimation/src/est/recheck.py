from pathlib import Path
import numpy as np
import adaptive
import hashlib,csv
from concurrent.futures import ProcessPoolExecutor
t=np.linspace(-1.,1.,10)
def mix(seed,n,lo=.10,hi=1.5,cap=100):
    r=np.random.default_rng(seed)
    d=np.exp(r.uniform(np.log(lo),np.log(hi),n)); beta=np.exp(r.uniform(0,np.log(cap),n))
    theta=r.uniform(-np.pi,np.pi,n)
    sigma=np.exp(r.uniform(np.log(.002),np.log(.1),n))
    mid=r.uniform(-np.pi/2+d/2,np.pi/2-d/2,n)
    side=r.choice([1,-1],size=n)
    ph=r.uniform(-np.pi,np.pi,n)
    v=np.exp(1j*((mid-side*d/2)[:,None]*t+theta[:,None]))+beta[:,None]*np.exp(1j*(mid+side*d/2)[:,None]*t)
    y=v*np.exp(1j*ph[:,None])+sigma[:,None]*np.sqrt(r.uniform(size=(n,10)))*np.exp(2j*np.pi*r.uniform(size=(n,10)))
    return y,mid[:,None]+np.array([-.5,.5])*d[:,None],beta,theta,sigma
def draw(seed,snr,n=5000):
    rng=np.random.default_rng(seed)
    d=np.exp(rng.uniform(np.log(.075),np.log(1.65),n))
    beta=np.exp(rng.uniform(0,np.log(115),n))
    center=rng.uniform(-np.pi/2+d/2,np.pi/2-d/2)
    ph=rng.uniform(-np.pi,np.pi,n)
    rel=rng.uniform(-np.pi,np.pi,n)
    side=rng.choice([-1,1],n)
    y=np.exp(1j*((center+side*d/2)[:,None]*t+ph[:,None]))
    y+=np.exp(1j*((center-side*d/2)[:,None]*t+(ph+rel)[:,None]))/beta[:,None]
    w=(rng.normal(size=y.shape)+1j*rng.normal(size=y.shape))/np.sqrt(2.)
    y+=w*10**(-snr/20)
    return y,center[:,None]+d[:,None]*np.array([-.5,.5]),beta
def randomcase(theta,sigma,d,beta,seed,n=10000):
    r=np.random.default_rng(seed)
    mid=r.uniform(-np.pi/2+d/2,np.pi/2-d/2,n)
    side=r.choice([1,-1],size=n)
    ph=r.uniform(-np.pi,np.pi,n)
    v=np.exp(1j*((mid-side*d/2)[:,None]*t+theta*np.pi/180))+beta*np.exp(1j*(mid+side*d/2)[:,None]*t)
    y=v*np.exp(1j*ph[:,None])+sigma*np.sqrt(r.uniform(size=(n,10)))*np.exp(2j*np.pi*r.uniform(size=(n,10)))
    return y,mid[:,None]+np.array([-.5,.5])*d
