from numpy import*
def f(x):
 r=abs(x);r=r/sqrt(mean(r*r))
 h=lambda k:abs(fft.fft(exp(1j*k*angle(x))*r,512)).max()/len(x)
 if h(2)>.46:return 0
 if std(r)<.253:return 1+(h(4)<.33)
 return 3 if mean(cos(10*r-.8))<-.13 else 5-(mean(cos(20*r-.65))<-.07)
