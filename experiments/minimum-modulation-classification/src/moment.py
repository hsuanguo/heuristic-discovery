from numpy import*
def f(x):
 x=x/sqrt(mean(abs(x)**2));r=abs(x)
 h=lambda k:abs(fft.fft(x**k,512)).max()/len(x)
 if std(r)<.266:return 0 if h(2)>.37 else 1+(h(4)<=.47)
 m=mean(r**4)
 return 3 if m<1.36 else 4 if m<1.39 else 5
