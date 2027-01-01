#include "profile.cpp"
// Quadrature in center c and u=4 sin^2(s/9). Conditional profile gives
// location/scale, polynomials evaluate LS exactly on the integration nodes.
struct Fact {
 Z p[2][5]{};
 Fact(const Z*y,const Axis &ax){
    for(int i=0;i<5;i++){
        Z l=y[4-i]*conj(ax.x[i]),r=y[5+i]*ax.x[i];
        for(int j=0;j<=i;j++){
            p[0][j]+=(r+l)*sys.coeff[0][i][j];
            p[1][j]+=(r-l)*sys.coeff[1][i][j];
        }
    }
 }
};
inline double p4(double x){return sq(sq(x));}
inline double p8(double x){return sq(p4(x));}
inline double kurt(const Z* y,const Axis &a,double t,Z x,Z b,double e){
  double cx=sqrt(1.-t),sn=sqrt(t),c2=1.-2.*t,s2=2*cx*sn;
  double sum=0; Z ib=Z(-b.imag(),b.real());
  for(int i=0;i<5;i++){
    Z l=y[4-i]*conj(a.x[i]),r=y[5+i]*a.x[i];
    Z p=x*cx,q=ib*sn;
    sum+=sq(norm(r-p-q))+sq(norm(l-p+q));
    double cn=cx*c2-sn*s2;sn=sn*c2+cx*s2;cx=cn;
  }
  return 10*sum/sq(e);
}
// q(delta) is proportional to (1+|delta|^2)^(-10) on C^2.
// beta(2,8) for |delta|^2/(1+|delta|^2), uniform split of its power.
struct Delta{Z x,b; double mag;};
#ifndef NQ
#define NQ 65536
#endif
const int nq=NQ;
// Deterministic four-dimensional lattice, not a fitted lookup table.
struct Cubature{
 Delta q[nq];
 Cubature(){
   auto frac=[](double a){return a-floor(a);};
   double p=1.1673039782614187;
   for(int j=0;j<nq;j++){
     double d=j+.5;
     double r=frac(d/p),s=frac(d/(p*p)),a=2*pi*frac(d/pow(p,3)),b=2*pi*frac(d/pow(p,4));
     double l=0,h=1;
     for(int k=0;k<42;k++){
       double z=(l+h)*.5;
       if(p8(1-z)*(1+8*z)>r)l=z;else h=z;
     }
     double M=l/(1-l);
     q[j]={polar(sqrt(M*s),a),polar(sqrt(M*(1-s)),b),1.+M};
   }
 }
} cub;
struct Seed {double t,er,dx,db,iw;Z x,b,z;};
double corr(const Z*y,const Axis&ax,const Seed&s,const Delta&u){
   Z x=s.x+u.x*s.z*s.dx,b=s.b+u.b*s.z*s.db;
   double A=2.5*norm(x+b),B=2.5*norm(x-b),weak=min(A,B),strong=max(A,B);
   if(weak*13225<strong)return 0;
   double t=s.t,cx=sqrt(1.-t),sn=sqrt(t),c2=1.-2.*t,s2=2*cx*sn;
   double m=weak*4e-6; Z ib=Z(-b.imag(),b.real());
   for(int i=0;i<5;i++){
     Z l=y[4-i]*conj(ax.x[i]),r=y[5+i]*ax.x[i];
     Z p=x*cx,q=ib*sn;
     m=max(m,10*max(norm(r-p-q),norm(l-p+q)));
     double cn=cx*c2-sn*s2;sn=sn*c2+cx*s2;cx=cn;
   }
   if(m>=weak*.01)return 0.;
   double r=s.er*u.mag/m,r0=m/(weak*.01);
   return p8(r)*sq(r)*(1-p8(r0)*sq(r0))*s.iw/(A*B);
}

struct Particle {double c,s,w[5],phase;};
struct Mom {
 double c=0,s=0,cc=0,ss=0,cs=0,ph=0,m=0;
 void add(double a,double b,double p,double mass){
   m+=mass;c+=mass*a;s+=mass*b;cc+=mass*a*a;ss+=mass*b*b;cs+=mass*a*b;ph+=mass*p;
 }
 void dump(double *y){
   y[0]=c/m;y[1]=s/m;y[2]=sqrt(max(0.,cc/m-sq(y[0])));y[3]=sqrt(max(0.,ss/m-sq(y[1])));
   y[4]=(cs/m-y[0]*y[1])/(y[2]*y[3]+1e-15);y[5]=ph/m;y[6]=m;
 }
};
// Nonlinear projection of frequency axes before 2-D range addition.
// center the map at the inverse-gap-weighted center, with finer bins
// around it and wide bins in the tails. The endpoints phi(c +/- 2h)
// share the central coordinate phi(c) which is reused on both axes.
template<int N> struct Stretch{
 static constexpr int K=N+3;
 double b[K*K]{};
 struct Edge{int i;double f;};
 static Edge edge(double x){x=clamp(x,0.,double(N));int i=int(x);return {i,x-i};}
 void corner(Edge x,Edge y,double w){
   double *a=b+x.i+K*y.i;
   a[0]+=w*(1-x.f)*(1-y.f);a[1]+=w*x.f*(1-y.f);
   a[K]+=w*(1-x.f)*y.f;a[K+1]+=w*x.f*y.f;
 }

 double s0,ir;
 double phi(double t){return t/(1+abs(t)*ir);}
 double psi(double t){return t/max(.05,1-abs(t)*ir);}
 void add(double x,double h,double w){
    double mid=phi(x);
    Edge l=edge(N*.5+phi(x-h)+s0),r=edge(N*.5+mid+s0),d=edge(N*.5+mid-s0),u=edge(N*.5+phi(x+h)-s0);
    if(l.i==N||d.i==N||(r.i==0&&r.f==0)||(u.i==0&&u.f==0))return;
    corner(l,d,w);corner(l,u,-w);corner(r,d,-w);corner(r,u,w);
 }
  void best(double lambda,int radius,double &c,double &s,double g,double mass){
   for(int i=0;i<N;i++){
    double v=0;
    for(int j=0;j<N;j++){int t=i*K+j;v+=b[t];b[t]=v+(i?b[t-K]:0);}
   }
   double mx=-1.,cx=0,sy=0;
   double val[K*K];
   int J=N/2;
   for(int i=1;i<N-1;++i)for(int j=1;j<N-1;++j){
     int t=i*K+j;
     
     double score=.125*(4*b[t]+b[t-1]+b[t+1]+b[t-K]+b[t+K])/mass;

     if(s0+(i-j)*.5<=0.)score=-1.;
     val[t]=score;
     if(score>mx){mx=score;cx=j;sy=i;}
   }
   double ix=0,iy=0,m=0;
   for(int i=max(1,int(sy)-radius);i<=min(N-2,int(sy)+radius);i++)for(int j=max(1,int(cx)-radius);j<=min(N-2,int(cx)+radius);j++){
    double w=1./(1.+sq(lambda*(mx-val[i*K+j])));
    ix+=w*(j-J);iy+=w*(i-J);m+=w;
   }
   double a=psi(ix/m-s0),d=psi(iy/m+s0);
   c+=.5*g*(a+d);s=max(0.,g*.5*(d-a));
 }
};
template<int N> void warp(double bias,int mode,double factor,double lambda,int radius,const vector<Particle>&v,int k,double *o,double top){
 double c=o[7],s=o[8],g=(factor*max(s,o[1]));
 if(o[2]+o[3]<s*.20){o[7]=o[0];o[8]=o[1];return;}
 Stretch<N> grid; grid.ir=1./mode; grid.s0=bias*grid.phi(s/g);
 for(const auto&r:v){
    double w=r.w[k];
    if(w<top*.0001)continue;
    double a=(r.c-c)/g;
    grid.add(a,2*r.s/g,w);
    
 }
 grid.best(lambda,radius,c,s,g,o[6]);o[7]=c;o[8]=s;
}


void vote(const vector<Particle>&v,int k,double *o,double top){
   warp<49>(.8,48,.046,200.,2,v,k,o,top);
}
// Estimate the rotation of the best one-tone fit by Newton iteration.
double anchor(const Z *y,double start){
    auto t=start;
    for(int it=0;it<3;it++){
        Axis ax(t);Z p=0,q=0,r=0;
        for(int i=0;i<5;i++){
            Z l=y[4-i]*conj(ax.x[i]),h=y[5+i]*ax.x[i];double u=(2*i+1)/9.;
            p+=h+l;q+=u*(h-l);r+=u*u*(h+l);
        }
        t=clamp(t+clamp((q*conj(p)).imag()/max(.1,dot(r,p)-norm(q)),-.6,.6),-H,H);
    }
    return t;
}
extern "C" void integral(int n,const Z *y,int M,const double*z,const double*values,double*out){
 vector<Axis> ax;for(int j=0;j<=M;j++)ax.emplace_back(j*pi/M-H);
 vector<Seed> S;vector<Particle> v;v.reserve((M+1)*12);
 for(int i=0;i<n;i++, y+=10,z+=7,values+=(M+1)*7,out+=70){
   v.clear();S.clear();
   double best=z[0],cut=best*12;
   Mom mom[5];double mx[5]{};
   Z h=0.;for(int j=1;j<10;j++)h+=y[j]*conj(y[j-1]);
   double base=anchor(y,clamp(4.5*arg(h),-H,H));
   Axis ax0(base);Z zz=0,slope=0;
   for(int j=0;j<5;j++){
    Z a=y[4-j]*conj(ax0.x[j]),b=y[5+j]*ax0.x[j];
    zz+=a+b;slope+=(b-a)*((2*j+1)/9.);
   }
   double linear=abs(dot(slope,zz))/sqrt((norm(zz)+1e-20)*4.074074074074074*best);
   double curved=sqrt(max(0.,(1.-.1*norm(zz))/best-sq(linear)-1.));

   int seq=0; Z unit=zz/max(1.e-50,abs(zz));auto row=[&](double c,const Axis &a,double e,double s,double curve,double cell){
    if(e>cut||a.umax<1e-14)return;
    Fact q(y,a);
    double mode=4*sq(sin(s/9)),du=sqrt(e/max(.04,curve)/8.);
    double lo=max(4*sq(sin(.005/9)),mode-5*du),hi=min({a.umax,mode+5*du,4*sq(sin(.825/9))});
    if(lo>=hi)return;
    double pred=4*sq(sin((base-c)/9));
    double delta=1.55*sqrt(best)*sqrt(0.4+sq(linear));
    double scale=3*sqrt(pred)*max(0.008*sqrt(pred),delta/4.5);
    double l0=atan((lo-pred)/max(1e-14,scale)),h0=atan((hi-pred)/max(1e-14,scale));
    bool adjust=pred>1e-12 && scale<(hi-lo)*0.4 && abs(pred-.5*(hi+lo))<.5*(hi-lo);
    int count=lo<du?55:18;
    if(adjust) count=64;
    double qshift=fmod(.5+seq++*.6180339887498949,1.);
    for(int j=0;j<count;++j){
     double f=(j+qshift)/count;
     double u=lo+(hi-lo)*(count==55?f*sq(f):f);
     double step=cell*(hi-lo)/count*(count==55?3*sq(f):1);
     if(adjust){
        double a=tan(l0+(h0-l0)*f);
        u=pred+scale*a;
        step=cell*(h0-l0)/count*scale*(1+sq(a));
     }
     Eval l=proj(q.p[0],sys.den[0],u),r=proj(q.p[1],sys.den[1],u);
     double er=max(1.e-14,1.-l.e-r.e);
     if(er>cut)continue;
     double t=u*.25;
     Z x=l.z*(l.d/sqrt(1-t)),w=r.z*(r.d/sqrt(t));
     Z b=Z(w.imag(),-w.real());
     double gram=(1-t)*t/(25*l.d*r.d);
     double aa=2.5*norm(x+b),bb=2.5*norm(x-b);
     double strong=max(aa,bb),weak=min(aa,bb);
     double hw=er/(8.*gram),ph=2*abs((x*conj(b)).imag())/max(1.e-20,abs(x+b)*abs(x-b));
     double half=9*asin(sqrt(t));
     // Soft upper taper only. The density has support down to zero.
     if(half<.005||half>.825)continue;double prior=tan(half/9)/(half/9);
     double p=step*p8(best/er)*prior*1.5/max(.55,H-half)/(u*gram*(strong+hw)*(weak+.25*hw+strong*.000038));
     double radius=er/(weak+.25*hw+1e-30);
     double disk=1./((1+p4(1.60e-6/radius))*(1+p4(radius/.0038)));

     double shape=exp(clamp((1.5-kurt(y,a,t,x,b,er))*2.5,-8.,1.5));
     double rd=p*(.0001+disk)*shape;
     // Proposal over frequency pairs, before correcting the amplitude integral.
     double mass[5]={0,0,0,rd*(half>=.0375?3.:(half>=.015?2.4:1.)),0};
     S.push_back({t,er,sqrt(er*l.d/(1-t)),sqrt(er*r.d/t),(strong+hw)*(weak+.25*hw+strong*.000038)/((.0001+disk)*shape),x,b,unit});
     v.push_back({c,half,{mass[0],mass[1],mass[2],mass[3],mass[4]},ph});
     mom[3].add(c,half,ph,mass[3]);
    }
   };
   double grid=pi/M;
   int mid=int(round((base+H)/grid));
   int jlo=max(1,mid-6),jhi=min(M-1,mid+6);
   for(int j=1;j<M;j++){
    if(j>=jlo&&j<=jhi)continue;
    const double*a=values+7*j;
    row(a[1],ax[j],a[0],a[2],a[5],1.);
   }
   double R=(jhi==M-1?H:(jhi+.5)*grid-H)-base;
   double L=base-(jlo==1?-H:(jlo-.5)*grid-H);
   for(double rad : {R,-L}){
    if(abs(rad)<1e-12)continue;
    constexpr int N=112;
    for(int j=0;j<N;j++){
        double f=(j+.5)/N;double pos=base+rad*sq(f)*f;
        Axis ax0(pos);auto sol=point(y,pos,ax0);
        row(pos,ax0,sol.e,sol.s,sol.curve,3*sq(f)*abs(rad)/(N*grid));
    }
   }
   out[9]=linear;out[10]=curved;out[11]=base;
   if(v.empty()||mom[3].m==0){
    for(int k=0;k<5;k++){
     double*o=out+14*k;for(int j=0;j<14;j++)if(k>0||j<9||j>11)o[j]=0.;
     o[0]=o[7]=z[1];o[1]=o[8]=z[2];o[6]=1.e-14;
    }
    continue;
   }
   double tot=mom[3].m;double u0=tot/nq;
   double cdf=0;int j=0;
   Mom alt[5];double am[5]{};
   for(int a=0;a<(int)v.size();a++){
      auto& pt=v[a];cdf+=pt.w[3];
      Axis ax(pt.c);
      double w=0.;
      while(j<nq&&(j+.5)*u0<cdf){w+=corr(y,ax,S[a],cub.q[j]);j++;}
      double mass=w/(pt.s>=.0375?3.:(pt.s>=.015?2.4:1.));
      double h=pt.s;
      double d=2*h;
      auto wt=[&](double B,double D){return d>.075?3.:(d>.03?B:D);};
      double law[5]={wt(2.4,.975),wt(8./3,4./3),wt(2.6,1.25),wt(2.,1.),wt(3.,1.5)};
      for(int k=0;k<5;k++){
        pt.w[k]=mass*law[k];alt[k].add(pt.c,pt.s,pt.phase,pt.w[k]);am[k]=max(am[k],pt.w[k]);
      }
   }
   for(int k=0;k<5;k++){
    double *o=out+14*k;
    if(alt[k].m<=0){o[7]=z[1];o[8]=z[2];o[13]=0;continue;}
    mx[k]=am[k];mom[k]=alt[k];
    mom[k].dump(o);
    double a=0,b=0,m=0;
    for(const auto& r:v){
     double w=r.w[k]/r.s;
     a+=r.c*w;b+=r.s*w;m+=w;
    }
    o[7]=a/m;o[8]=b/m;
    o[13]=mx[k]/mom[k].m;
    if(k>0)for(int j=9;j<13;j++) o[j]=0;
    vote(v,k,o,mx[k]);
   }
 }
}
