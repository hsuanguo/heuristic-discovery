"""Reconstruct all statistics, no compiled libraries needed."""
import csv, hashlib, numpy as np
from pathlib import Path
from statistics import NormalDist
W=np.log([22.,2.5,3.]);W/=W.sum()
L=np.log([22.,2.5,165.])*np.array([2.025,1.425,.975]);L/=L.sum()
Z=NormalDist().inv_cdf(1-.05/3)
labels=['A','B','D','direct']
def check():
    for s in Path('lock.sha256').read_text().splitlines():
        h,name=s.split()
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==h
def get():
    check()
    ret=[]
    for k,s in enumerate(labels):
        z=np.load('out/'+s+'.npz')
        n=[21,23,12,8][k]
        assert z['seed'].tolist()==[862350000+1000*k+j for j in range(n)]
        assert np.allclose(z['loss'].reshape(n,5000,-1)[:,:32],abs(z['audit']-z['f'].reshape(n,5000,2)[:,:32,None,:]).max(3)/np.diff(z['f'].reshape(n,5000,2)[:,:32]),equal_nan=True)
        if k==0:names=z['names'].tolist()
        assert z['names'].tolist()==names
        ret.append(np.c_[np.diff(z['f']).ravel(),z['fall'],z['loss']])
    allrows=np.concatenate(ret)
    gap=allrows[:,0]
    assert len(allrows)==320000 and gap.min()>=.01 and gap.max()<=1.65
    groups=[allrows[gap>=.075],allrows[(gap>=.03)&(gap<.075)],allrows[gap<.03]]
    return names,groups,ret
def write(name,rows):
    with open('out/'+name+'.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def wilson(p,n):
    h=Z*Z/n
    return (p+h/2-Z*np.sqrt((p*(1-p)+.25*h)/n))/(1+h)
def main():
    names,groups,raw=get()
    details=[];main=[];paired=[]; slices=[]
    h=names.index('Primary')
    for tol in [.5,.25]:
        hits=[(v[:,2:]<tol).astype(float) for v in groups]
        sizes=np.array([len(x) for x in hits])
        means=np.array([a.mean(0) for a in hits])
        err=np.array([a.var(0,ddof=1)/len(a) for a in hits])
        c=W@means; cse=np.sqrt((W**2)@err)
        for i,name in enumerate(names):
            A,B,D=means[:,i]
            b=(raw[3][:,2+i]<tol).mean()
            combo=L@np.array([A,B,c[i]])
            main.append(dict(method=name,tol=tol,A=A,B=B,C=c[i],D=D,direct_C=b,weighted_score=combo,
              A_lower=wilson(A,sizes[0]),B_lower=wilson(B,sizes[1]),C_lower=c[i]-Z*cse[i],C_se=cse[i]))
            d=[x[:,h]-x[:,i] for x in hits]
            v=np.array([x.var(ddof=1)/len(x) for x in d])
            for s,weight in zip('ABDC',list(np.eye(3))+[W]):
                dx=weight@(means[:,h]-means[:,i])
                sd=np.sqrt((weight**2)@v)
                paired.append(dict(versus=name,tol=tol,group=s,delta=dx,se=sd,lo95=dx-1.96*sd,hi95=dx+1.96*sd))
            for s,a in zip(['A','B','D','raw_A','raw_B','raw_D','direct_C'],groups+raw):
                details.append(dict(method=name,tol=tol,group=s,n=len(a),hits=(a[:,i+2]<tol).sum(),hit=(a[:,i+2]<tol).mean(),invalid=(~np.isfinite(a[:,i+2])).sum(),primary_fallbacks=int(a[:,1].sum())))
            for l,r in [(.075,.10),(.10,.15),(.075,.15),(.15,.30),(.30,1.65)]:
                a=groups[0];a=a[(a[:,0]>=l)&(a[:,0]<r)]
                a1=a[:,h+2]<tol;a2=a[:,i+2]<tol
                slices.append(dict(method=name,tol=tol,lo=l,hi=r,n=len(a),rate=a2.mean(),net=a1.sum()-a2.sum(),wins=(a1&~a2).sum(),losses=(a2&~a1).sum()))
            if tol==.5:print(name,np.round(100*np.array([A,B,c[i],D,b,combo]),4))
    write('scores',main);write('paired',paired);write('counts',details);write('slices',slices)
if __name__=='__main__':main()
