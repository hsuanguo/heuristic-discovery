// Restricted Bayes error for fixed gap IQ observations. See proof.md.
#include <algorithm>
#include <cmath>
#include <complex>
#include <random>
#include <cstdio>
#include <cstdlib>
#include <cassert>
using namespace std;
using Z=complex<double>;
struct pt{double x,y;};
struct Poly{
  pt v[90],w[90];int n;
  void init(double xl,double xh,double yl,double yh){
    n=4;v[0]={xl,yl};v[1]={xh,yl};v[2]={xh,yh};v[3]={xl,yh};
  }
  void clip(double a,double b,double c){
    if(!n)return;
    int k=0;
    auto h=[&](pt p){return a*p.x+b*p.y+c;};
    pt u=v[n-1];double fu=h(u);
    for(int j=0;j<n;j++){
      pt t=v[j];double ft=h(t);
      if((fu<0)!=(ft<0)){double r=fu/(fu-ft);w[k++]={u.x+(t.x-u.x)*r,u.y+(t.y-u.y)*r};}
      if(ft>=0)w[k++]=t;
      u=t;fu=ft;
    }
    assert(k<90); n=k;copy(w,w+k,v);
  }
  double area()const{
    double s=0;for(int i=2;i<n;i++)s+=(v[i].x-v[0].x)*(v[i-1].y-v[0].y)-(v[i-1].x-v[0].x)*(v[i].y-v[0].y);
    return .5*abs(s);
  }
};
const double d=2*M_PI*.002,W=2*M_PI*(1./9-.002);
constexpr double Bmin=.50, Bmax=114,Tmax=1.55;
mt19937_64 eng;
double rnd(){return ((eng()>>11)+.5)*0x1p-53;}
// Density 1.7 - 1.4 x on the unit interval.
double tilt(){double u=rnd();return 2*u/(1.7+sqrt(2.89-2.8*u));}
constexpr int Rcount=8,Tcount=8;
constexpr double Rstep=1.42,Tstep=5.25;
double trial(int N){
  double tx=tilt(),sx=tilt();
  double H=Bmin*exp(log(Bmax/Bmin)*rnd()),T=Tmax*tx,s=sin(T),a=cos(T);
  double sigma=.1*exp(-log(50)*sx),offset=W*(rnd()-.5);
  int sign=rnd()>.5?1:-1;
  double P=(H*H/(1+H*H+2*H*a))*(log(Bmax/Bmin)/log(115))*(Tmax/M_PI);
  P/=((1.7-1.4*tx)*(1.7-1.4*sx));
  double q[90],angle[90],amp[90],Zr[90],Zi[90];
  for(int L=0;L<N;L++){
    int j=L%2==0?L/2:N-1-L/2;
    double z=d*(j-.5*(N-1));
    Zr[j]=1-cos(z); Zi[j]=sin(z);
    Z u=Z(H,0)+Z(a,-s)*Z(Zr[j],-Zi[j]);
    Z y=(sign==1?u:conj(u))+polar(sigma*sqrt(rnd()),2*M_PI*rnd());
    angle[j]=arg(y);amp[j]=abs(y);
  }
  double SA=0,SB=0,hi=-10,lo=10;
  double RH=Rstep*sigma/N, TT=Tstep*sigma/(N*N*d);
  int Ri=int((H-Bmin)/RH)%Rcount,Ti=int(T/TT)%Tcount;
  Poly sides[Rcount*Tcount][2];double wt[Rcount*Tcount];
  int used=0;
  for(int ii=0;ii<Rcount;ii++)for(int jj=0;jj<Tcount;jj++){
    double H1=H+(ii-Ri)*RH,T1=T+(jj-Ti)*TT;
    if(H1>Bmax||T1>Tmax||H1<Bmin||T1<0)continue;
    double a1=cos(T1),s1=sin(T1);
    wt[used]=H1/(H1*H1+1+2*H1*a1);
    double phi[90];
    bool ok=true;
    // A cheap feasibility check on eight sample magnitudes.
    for(int L=0;L<8;L++){
      int j=L*(N-1)/7;
      double X=H1+a1*Zr[j]-s1*Zi[j],Y=-a1*Zi[j]-s1*Zr[j];
      double R=sqrt(X*X+Y*Y);
      if(abs(amp[j]-R)>sigma){ok=false;break;}
    }
    if(!ok)continue;
    for(int L=0;L<N;L++){
      int j=L%2==0?L/2:N-1-L/2;
      double X=H1+a1*Zr[j]-s1*Zi[j],Y=-a1*Zi[j]-s1*Zr[j];
      double R=sqrt(X*X+Y*Y);
      if(abs(amp[j]-R)>sigma){ok=false;break;}
      q[j]=2*asin(sqrt(max(0.,(sigma*sigma-pow(R-amp[j],2))/(4*R*amp[j]))));
      phi[j]=atan2(Y,X);
    }
    if(!ok)continue;
  for(int i=0;i<2;i++){
    int side=i==1?1:-1;
    Poly& A=sides[used][i];
    double off=offset+(side-sign)*.5*d;
    auto m=[&](int j){return angle[j]-side*phi[j];};
    A.init(-W*.5-off,W*.5-off,m(0)-q[0],m(0)+q[0]);
    for(int L=1;L<N&&A.n;L++){
      int j=L%2==0?L/2:N-1-L/2;
      A.clip(j,1,-m(j)+q[j]);A.clip(-j,-1,m(j)+q[j]);
    }
  }
  Poly &A=sides[used][0],&B=sides[used][1];
  if(A.n==0&&B.n==0)continue;
  SA+=wt[used]*A.area();SB+=wt[used]*B.area();
  for(int i=0;i<A.n;i++)hi=max(hi,A.v[i].x);
  for(int i=0;i<B.n;i++)lo=min(lo,B.v[i].x);
  used++;
  }
  double D=SA+SB;
  if(!(D>0))return 0;
  double lb=min(SA,SB);

  if(lo<hi){
    lb=0;
    for(int j=0;j<12;j++){
      double t=(lo+hi)*.5;double v=0,w=0;
      for(int l=0;l<used;l++){
        Poly C,F;
        C.n=sides[l][0].n;F.n=sides[l][1].n;
        copy_n(sides[l][0].v,C.n,C.v);copy_n(sides[l][1].v,F.n,F.v);
      C.clip(-1,0,t);F.clip(1,0,-t);
      v+=wt[l]*C.area();w+=wt[l]*F.area();}lb=max(lb,min(v,w));
      if(v>w)hi=t;else lo=t;
    }
  }
  return P*(lb/D);
}
#ifndef POLY_TEST
int main(int argc,char** argv){
 if(argc!=4)return 1;
 int N=atoi(argv[1]),n=atoi(argv[2]);auto seed=strtoull(argv[3],nullptr,10);
 if((N!=37&&N!=38)||n<=0)return 2;
 eng.seed(seed);
 long double sum=0,sq=0,logprod=0;
 double lambda=N==38?.30:1.2;
 double threshold=N==38?.01002:.0105;
 for(int j=0;j<n;j++){
    double x=trial(N);
    assert(isfinite(x) && x>=0 && x<=3.5);
    sum+=x;sq+=x*x;
    logprod+=log1p(lambda*(x-threshold));
 }
 printf("N=%d n=%d seed=%llu mean=%.10Lf se=%.10Lf threshold=%.8f lambda=%.2f logproduct=%.8Lf cutoff=%.8f\n",N,n,seed,sum/n,sqrt((sq/n-(sum/n)*(sum/n))/(n-1)),threshold,lambda,logprod,log(2000.));
}
#endif
