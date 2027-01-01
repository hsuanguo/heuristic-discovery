from numpy import*
def f(x):
 m=mean;a=fft.fft(x**4,4096);k=argmax(abs(a))
 z=x*exp(-.25j*(angle(-a[k])+pi*k*r_[:x.size]/2048))/m(abs(x))
 b,d,e=m(-cos(outer([4,9,19],z.view('d'))),1)
 return argmax([abs(m(z[::2]**2))-.1,b-.06,-m(cos(4.1*abs(z))),d,e,.2])
