from numpy import*
def f(x):
 m=mean;r=abs(x);r/=m(r)
 h=lambda k:abs(fft.fft(exp(k*angle(x))*r*r,512)).max()/len(x)
 return 0 if h(2j)>.5 else 1+(h(4j)<.32)if std(r**1.5)-1.8*std(r)>-.11 else 3 if m(sinc(3.3*r))<-.015 else 5-(m(sin(19.8*r)/(r+.1))<-.08)
