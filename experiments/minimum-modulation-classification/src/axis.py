from numpy import*
def f(x):
 a=fft.fft(x**4,4096);k=argmax(abs(a))
 z=x*exp(-.25j*angle(-a[k])-.5j*pi*fft.fftfreq(4096)[k]*arange(x.size))/sqrt(mean(abs(x)**2))
 return argmax([1*abs(mean(z*z)),*mean(-cos(outer([4.7,3.4,10,20.2],z.view(float))),1),.26])
