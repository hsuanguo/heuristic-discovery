from numpy import*
def f(x):
 x=x/sqrt(mean(abs(x)**2));r=abs(x)
 h=lambda k:abs(fft.fft(x**k,512)).max()/len(x)
 if std(r)<.266:return 0 if h(2)>.37 else 1+(h(4)<=.47)
 return 3 if mean(cos(10*r-.8))<-.13 else 4 if mean(cos(20*r-.65))<-.07 else 5
