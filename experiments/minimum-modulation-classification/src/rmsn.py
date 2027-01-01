from numpy import*
def f(x):
 m=mean;r=abs(x);r/=sqrt(m(r*r))
 h=lambda k:abs(fft.fft(exp(k*angle(x))*r*r,512)).max()/len(x)**.5
 return 0 if h(2j)>6 else 1+(h(4j)<3.5)if std(r*r)-2.7*std(r)>-.256 else 3 if m(sinc(3.7*r))<-.01 else 5-(m(sinc(7*r))<-.0035)
