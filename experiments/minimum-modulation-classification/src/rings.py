from numpy import*
def f(x):
 x=x/sqrt(mean(abs(x)**2));r=abs(x)
 h=lambda k:abs(fft.fft(x**k,512)).max()/len(x)
 if std(r)<.266:return 0 if h(2)>.37 else 1+(h(4)<=.47)
 return 3 if -mean(abs(r-.45)<.09)<-.125 else 4 if -mean(abs(r-.22)<.07)<-.045 else 5
