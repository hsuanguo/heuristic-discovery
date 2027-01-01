"""Two-tone sample-size study. No metadata beyond a matrix of signals is given to estimate()."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
import sys, ctypes as ct
from pathlib import Path
import numpy as np
from scipy.stats import beta
from concurrent.futures import ProcessPoolExecutor
import csv
ROOT=Path(__file__).resolve().parent
dll=ct.CDLL(str(ROOT/'fit.so'))
dll.fit.argtypes=[ct.c_int,ct.c_int]+[ct.c_void_p]*3+[ct.c_int]*2
dll.fit.restype=None
def synth(r,n,N,case):
    # Sampling rate 100 MHz. Positive test band shifted to 20.1 MHz.
    if case in ('A','B','C','D'):
        a,b={'A':(.075,1.65),'B':(.03,.075),'C':(.01,1.65),'D':(.01,.03)}[case]
        d=np.exp(r.uniform(np.log(a),np.log(b),n))/(9*np.pi)
    else:
        d=np.full(n,float(case)/100000.) # kHz
    center=.201+(r.random(n)-.5)*(1/9-d)
    f=center[:,None]+d[:,None]*np.array([-.5,.5])
    ratio=np.exp(r.uniform(0,np.log(115),n))
    radius=np.exp(r.uniform(np.log(.002),np.log(.1),n))
    amps=np.exp(2j*np.pi*r.random((n,2)))
    amps[np.arange(n),r.integers(0,2,n)]*=ratio
    t=np.arange(N)
    y=sum(amps[:,j,None]*np.exp(2j*np.pi*f[:,j,None]*t) for j in (0,1))
    y+=radius[:,None]*np.sqrt(r.random(y.shape))*np.exp(2j*np.pi*r.random(y.shape))
    return y,f,d,ratio,radius
def esprit(y):
    n,N=y.shape
    coarse=np.angle(np.sum(y[:,1:]*y[:,:-1].conj(),axis=1))
    # Demodulate then form regularly spaced, overlapping boxcar averages.
    z=y*np.exp(-1j*coarse[:,None]*np.arange(N))
    prefix=np.pad(np.cumsum(z,axis=1),((0,0),(1,0)))
    stride=min(8,max(1,N//16))
    k=N//stride
    length=N-(k-1)*stride
    b=prefix[:,length::stride]-prefix[:,:(k-1)*stride+1:stride]
    H=np.lib.stride_tricks.sliding_window_view(b,k//2,axis=1)
    R=H@H.conj().transpose(0,2,1)
    R+=R[:,::-1,::-1].conj()
    V=np.linalg.eigh(R)[1][:,:,-2:]
    left,right=V[:,:-1],V[:,1:]
    adj=left.conj().transpose(0,2,1)
    eig=np.linalg.eigvals(np.linalg.solve(adj@left,adj@right))
    return np.sort((coarse[:,None]+np.angle(eig)/stride)/(2*np.pi),axis=1)
def estimate(y,power=6,steps=15):
    z=np.ascontiguousarray(y/np.linalg.norm(y,axis=1,keepdims=True),np.complex128)
    init=esprit(z)
    ls=init.copy()
    robust=np.empty_like(ls)
    dll.fit(*z.shape,z.ctypes.data,ls.ctypes.data,robust.ctypes.data,power,steps)
    return np.stack([init,ls,robust],axis=1)
def run(job):
    case,N,n,seed,power,steps=job
    rng=np.random.default_rng(seed)
    counts=np.zeros(3,dtype=int)
    for i in range(0,n,512):
        y,f,d,ratio,radius=synth(rng,min(n-i,512),N,case)
        pred=estimate(y,power,steps)
        counts+=(np.abs(pred-f[:,None]).max(axis=2)<d[:,None]*.5).sum(axis=0)
    return (*job,*counts)

if __name__=='__main__':
    jobs=[]
    for i,params in enumerate(sys.argv[3:]):
        case,ns=params.split(':')
        for j,N in enumerate(map(int,ns.split(','))):
            jobs.append((case,N,int(sys.argv[1]),int(sys.argv[2])+1000*i+j,6,15))
    print('case,N,trials,seed,power,steps,esprit,ls,disk',flush=True)
    with ProcessPoolExecutor(6) as pool:
        for x in pool.map(run,jobs):
            print(*x,sep=',',flush=True)
