from numpy import*
def f(x):
 m=mean;r=abs(x);r/=sqrt(m(r*r))
 h=lambda k:abs(fft.fft(exp(k*angle(x))*r*r,512)).max()/len(x)
 return 0 if h(2j)>.5 else 1+(h(4j)<.29)if std(r*r)>2.7*std(r)-.256 else 3 if m(sin(11*r))<-.1 else 5-(m(sin(21*r))<-.06)
