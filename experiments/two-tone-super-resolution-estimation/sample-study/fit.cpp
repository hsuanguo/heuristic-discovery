// Two complex tones with arbitrary amplitudes. No true gap or noise level is passed.
#include <algorithm>
#include <cmath>
#include <complex>
#include <vector>
using namespace std;
using Z=complex<double>;
double inner(Z x,Z y){return real(x)*real(y)+imag(x)*imag(y);}
struct Row { double p,q,v,w; Z z; };
struct G {
 double pp=0,qq=0,pq=0,vp=0,vq=0,wp=0,wq=0,vv=0,ww=0,vw=0;
 Z yp={},yq={},yv={},yw={};
 void add(double r,const Row& a){
   auto [p,q,v,w,z]=a;
   pp+=r*p*p;qq+=r*q*q;pq+=r*p*q;
   vp+=r*v*p;vq+=r*v*q;wp+=r*w*p;wq+=r*w*q;
   vv+=r*v*v;ww+=r*w*w;vw+=r*v*w;
   yp+=r*p*z;yq+=r*q*z;yv+=r*v*z;yw+=r*w*z;
 }
 bool step(double u,Z& A,Z& B,double& dc,double& du){
   double d=pp*qq-pq*pq;
   if(!(d>1.e-12*pp*qq))return false;
   A=(qq*yp-pq*yq)/d; B=(pp*yq-pq*yp)/d;
   double av=(qq*vp-pq*vq)/d,bv=(pp*vq-pq*vp)/d;
   double aw=(qq*wp-pq*wq)/d,bw=(pp*wq-pq*wp)/d;
   vv-=av*vp+bv*vq;ww-=aw*wp+bw*wq;vw-=av*wp+bv*wq;
   Z rv=yv-vp*A-vq*B,rw=yw-wp*A-wq*B;
   // Residualized derivatives for center c and squared half-gap u.
   Z X=Z(0,-2)*B,Y=Z(0,2*u)*A;
   double cc=norm(X)*vv+norm(Y)*ww+2*inner(X,Y)*vw;
   double uu=norm(A)*vv+norm(B)*ww+2*inner(A,B)*vw;
   double cu=inner(X,A)*vv+inner(Y,B)*ww+(inner(X,B)+inner(Y,A))*vw;
   double gc=inner(X,rv)+inner(Y,rw),gu=inner(A,rv)+inner(B,rw);
   double D=cc*uu-cu*cu;
   if(!(D>1.e-15*cc*uu))return false;
   dc=clamp((uu*gc-cu*gu)/D,-.25,.25);
   du=clamp((cc*gu-cu*gc)/D,-.15,.15);
   return isfinite(dc)&&isfinite(du);
 }
};
extern "C" void fit(int count,int n,const Z* data,double* freq,double* robust,int power,int steps){
 vector<Row> row(n);vector<double> wt(n);
 for(int i=0;i<count;i++,data+=n,freq+=2,robust+=2){
   double c=(freq[1]+freq[0])*n*.5;
   double h=(freq[1]-freq[0])*n*.5,u=max(1.e-7,h*h);
   auto build=[&](){
     h=sqrt(u);double dt=2*M_PI/n, t0=-dt*(n-1)*.5;
     Z f=polar(1.,-t0*c),df=polar(1.,-dt*c);
     Z g=polar(1.,t0*h),dg=polar(1.,dt*h);
     for(int j=0;j<n;j++){
       double t=t0+dt*j,p=g.real(),q=g.imag()/h;
       row[j]={p,q,-.5*t*q,(t*p-q)*(.5/u),f*data[j]};
       f*=df;g*=dg;
     }
   };
   Z A=0.,B=0.;
   double dc=0,du=0,old=1.e300;
   for(int k=0;k<=7;k++){
     build(); G z;
     for(const auto& a:row) z.add(1.,a);
     if(!z.step(u,A,B,dc,du))break;
     double cost=-inner(A,z.yp)-inner(B,z.yq);
     if(cost>=old)break;
     freq[0]=(c-h)/n;freq[1]=(c+h)/n;old=cost;
     if(k==7||abs(dc)+abs(du)<1.e-9)break;
     c+=dc;u=max(1.e-7,u+du);
   }
   robust[0]=freq[0];robust[1]=freq[1];
   c=(freq[0]+freq[1])*n*.5;h=(freq[1]-freq[0])*n*.5;u=max(1.e-7,h*h);
   if(steps==0||h>.58)continue;
   build(); G z;
   for(const auto& a:row)z.add(1.,a);
   if(!z.step(u,A,B,dc,du))continue;
   // Minimize the sum of |residual|^(2*power) by damped local reweighting.
   double best=1.e300;
   for(int k=0;k<steps;k++){
     G w;double score=0.;
     for(int j=0;j<n;j++){
       auto& a=row[j];
       double e=norm(a.z-a.p*A-a.q*B);
       double r=1.;
       for(int m=1;m<power;m++)r*=e;
       score+=r*e;wt[j]=r;w.add(r,a);
     }
     if(score<best){
       robust[0]=(c-h)/n;robust[1]=(c+h)/n;best=score;
     }
     if(k+1==steps)break;
     Z Ar,Br;
     if(!w.step(u,Ar,Br,dc,du))break;
     double s=1./power;
     c+=s*dc;u=max(1.e-7,u+s*du);
     build();
     // Refit amplitudes at the new frequencies, using previous residual weights.
     double pp=0,qq=0,pq=0; Z yp=0.,yq=0.;
     // Carry forward the previous fitted envelope before applying a damped update.
     // The exact weighted projection of the new data uses fixed weights from above.
     for(int j=0;j<n;j++){
       auto& a=row[j];double r=wt[j];
       pp+=r*a.p*a.p;qq+=r*a.q*a.q;pq+=r*a.p*a.q;
       yp+=r*a.p*a.z;yq+=r*a.q*a.z;
     }
     double d=pp*qq-pq*pq;
     if(!(d>1.e-12*pp*qq))break;
     A+=(qq*yp-pq*yq)/d-Ar+(Ar-A)*s;
     B+=(pp*yq-pq*yp)/d-Br+(Br-B)*s;
   }
 }
}
