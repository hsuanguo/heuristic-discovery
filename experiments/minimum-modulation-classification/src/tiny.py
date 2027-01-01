from numpy import*
def f(x):
 m=mean;r=abs(x);v=exp(2j*diff(angle(x)))
 return argmax([abs(m(v)),abs(m(v*v)),*m(-cos(outer([4.2,8.3,18],r/m(r))),1),.16])
