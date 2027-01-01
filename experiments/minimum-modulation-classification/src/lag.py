from numpy import*
def f(x):
 m=mean;r=abs(x);r/=m(r);v=exp(2j*diff(angle(x)))
 return 0 if abs(m(v))>.3 else 1+(abs(m(v*v))<.24)if m(cos(4.1*r))<-.2 else 3 if m(sinc(3.3*r))<-.015 else 5-(m(sinc(6.4*r))<-.004)
