from numpy import*
def f(x):
 m=mean;r=abs(x);r/=m(r)
 h=lambda k,v:abs(fft.fft(exp(k*angle(x))*v,512)).max()/len(x)
 return 0 if h(2j,r*r)>.5 else 1+(h(4j,r*r)<.32)if m(cos(4*r))<-.22 else 3 if m(sinc(3.3*r))<-.015 else 5-(h(4j,t:=cos(18*r))-2*m(t)>.28)
