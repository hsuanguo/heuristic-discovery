from numpy import*
def f(x):
 a=fft.fft(x**4,4096);k=argmax(abs(a))
 z=x*exp(-.25j*(angle(-a[k])+pi*k*arange(x.size)/2048))/(std(x)or 1)
 b,c,d,e=mean(-cos(outer([5,3,10.2,20],z.view(float))),1)
 return argmax([abs(mean(z[::2]**2))-.3,b-.24,c-.1,d,e,.1])
