"""An interruptible sandwich for the exact minimum identifiable tracking RMS at every switch budget.
All cuts are between scored rows. A bin [l,r] covers inclusive cut indices; endpoints of data are fixed.
"""
import math
from dataclasses import dataclass
import numpy as np
from switches import xy,cost,Profile

class Costs:
    def __init__(self,X,y):
        self.X=X;self.y=y;self.n,self.m=X.shape
        H=np.column_stack((X,y))
        self.total=float(y@y)
        self.cache={};self.prefix={0:np.zeros((self.m+1,self.m+1))}
        # Keep the raw data and sparse prefix sufficient statistics.
        self.H=H
    def point(self,i):
        if i not in self.prefix:
            pos=min(self.prefix,key=lambda j:abs(i-j))
            h=self.H[min(pos,i):max(pos,i)]
            self.prefix[i]=self.prefix[pos]+(1 if i>pos else -1)*(h.T@h)
        return self.prefix[i]
    def add(self,pairs):
        todo=sorted(set((int(i),int(j)) for i,j in pairs if i<j and (int(i),int(j)) not in self.cache))
        for s in range(0,len(todo),256):
            jobs=todo[s:s+256]
            A=np.stack([self.point(j)-self.point(i) for i,j in jobs])
            G=A[:,:self.m,:self.m];h=A[:,:self.m,-1]
            # A full row rank fit on <=m rows has zero cost. Verify poorly conditioned cases directly.
            big=np.array([j-i>self.m for i,j in jobs])
            inds=np.flatnonzero(big)
            out=np.full(len(jobs),-1.)
            if len(inds):
                try:
                    C=np.linalg.cholesky(G[inds])
                    w=np.linalg.solve(C,h[inds,:,None])[:,:,0]
                    out[inds]=A[inds,-1,-1]-np.sum(w*w,axis=1)
                    diag=C.diagonal(axis1=-1,axis2=-2)
                    out[inds[np.min(diag,axis=1)<1.e-5*np.max(diag,axis=1)]]=-1.
                except np.linalg.LinAlgError:pass
            for idx,pair in enumerate(jobs):
                a=out[idx];i,j=pair
                if a<=1.e-10*self.total:
                    a=cost(self.X[i:j],self.y[i:j])
                self.cache[pair]=max(0.,float(a))
    def table(self,lo,hi,relax):
        # cost of samples common to all positions of two cuts, or cost for one concrete pair
        n=len(lo)
        starts=hi if relax else lo
        edges=[(i,j) for i in range(n-1) for j in range(i+1,n)]
        queries=[(starts[i],lo[j]) for i,j in edges]
        self.add(queries)
        T=np.full((n,n),np.inf)
        for (i,j),p in zip(edges,queries):
            T[i,j]=self.cache.get(p,0.)
        return T

def dp(T,K):
    n=len(T)
    A=T[0].copy()
    choices=[]
    f=[float(A[-1])];paths=[()]
    for k in range(1,K+1):
        B=A[:,None]+T
        C=np.argmin(B,axis=0)
        A=B[C,np.arange(n)]
        choices.append(C)
        if A[-1]>=f[-1]:
            f.append(f[-1]);paths.append(paths[-1])
        else:
            path=[];i=n-1
            for c in reversed(choices):
                i=int(c[i]);path.append(i)
            f.append(float(A[-1]));paths.append(tuple(reversed(path)))
    return np.array(f),paths
@dataclass
class Stage:
    profile:Profile
    cells:int
    fitted:int
    witnesses:list
    tightest:list
def levels(u,y,m=32,changes=6,cell=128,steps=6):
    if type(changes)!=int or changes<0 or type(cell)!=int or cell<1 or type(steps)!=int or steps<0:
        raise ValueError('invalid refinement request')
    X,z=xy(u,y,m)
    n=len(z);obj=Costs(X,z)
    groups=[(0,0)]+[(j,min(n-1,j+cell-1)) for j in range(1,n,cell)]+[(n,n)]
    for _ in range(steps+1):
        left=[i for i,j in groups];right=[j for i,j in groups]
        low,paths=dp(obj.table(left,right,True),changes)
        up,real=dp(obj.table(left,right,False),changes)
        yield Stage(Profile(np.sqrt(low/n),np.sqrt(up/n)),len(groups),len(obj.cache),
                   [tuple(left[i] for i in path) for path in real],
                   [tuple(groups[i] for i in path) for path in paths])
        split={groups[i] for k,path in enumerate(paths) if low[k]<up[k] for i in path if left[i]<right[i]}
        if not split:return
        refined=[]
        for l,r in groups:
            if (l,r) in split:
                t=(l+r)//2
                refined.extend([(l,t),(t+1,r)])
            else:refined.append((l,r))
        groups=refined
def profile(u,y,m=32,changes=6,cell=128,steps=6):
    obj=None
    for obj in levels(u,y,m,changes,cell,steps):pass
    return obj.profile
