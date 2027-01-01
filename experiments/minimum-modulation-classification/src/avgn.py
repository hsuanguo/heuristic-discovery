from numpy import*
def f(x):
 m=mean;r=abs(x);r/=m(r)
 h=lambda k:abs(fft.fft(exp(k*angle(x))*r*r,512)).max()/len(x)**.5
 return 0 if h(2j)>6.5 else 1+(h(4j)<4)if m(cos(4*r))<-.222 else 3 if m(sin(10.7*r)/(r+.1))<-.135 else 5-(m(sin(19.8*r)/(r+.1))<-.08)
