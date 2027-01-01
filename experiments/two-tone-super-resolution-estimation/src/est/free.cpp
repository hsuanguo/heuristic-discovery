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
struct Raster{
 static constexpr int N=43,K=N+3;
 double b[K*K]{};
 struct Edge{int i;double f;};
 static Edge edge(double x){x=clamp(x,0.,double(N));int i=int(x);return {i,x-i};}
 void corner(Edge x,Edge y,double w){
   double *a=b+x.i+K*y.i;
   a[0]+=w*(1-x.f)*(1-y.f);a[1]+=w*x.f*(1-y.f);
   a[K]+=w*(1-x.f)*y.f;a[K+1]+=w*x.f*y.f;
 }
 void add(double x,double y,double h,double w){
    Edge l=edge(x-h),r=edge(x+h),d=edge(y-h),u=edge(y+h);
    if(l.i==N||d.i==N||x+h<=0||y+h<=0)return;
    corner(l,d,w);corner(l,u,-w);corner(r,d,-w);corner(r,u,w);
 }
 void best(double &c,double &s,double g,double mass){
   for(int i=0;i<N;i++){
    double v=0;
    for(int j=0;j<N;j++){int t=i*K+j;v+=b[t];b[t]=v+(i?b[t-K]:0);}
   }
   double mx=-1.,cx=0,sy=0;
   double val[K*K];
   int J=N/2;
   for(int i=1;i<N-1;++i)for(int j=1;j<N-1;++j){
     int t=i*K+j;
     double x=(j-J)*g,y=(i-J)*g;
     double score=.125*(4*b[t]+b[t-1]+b[t+1]+b[t-K]+b[t+K])/mass;
     score-=.009*(sq(x)+sq(y))/(sq(s)+1.e-28);
     if(s+(y-x)*.5<=0.)score=-1.;
     val[t]=score;
     if(score>mx){mx=score;cx=j;sy=i;}
   }
   double ix=0,iy=0,m=0;
   for(int i=max(1,int(sy)-2);i<=min(N-2,int(sy)+2);i++)for(int j=max(1,int(cx)-2);j<=min(N-2,int(cx)+2);j++){
    double w=1./(1.+sq(70.*(mx-val[i*K+j])));
    ix+=w*(j-J);iy+=w*(i-J);m+=w;
   }
   c+=.5*g*(iy+ix)/m;s=max(0.,s+.5*g*(iy-ix)/m);
 }
};
void vote(const vector<Particle>&v,int k,double *o,double top){
 double c=o[7],s=o[8],g=(.072*max(s,o[1]));
 if(o[2]+o[3]<s*.20){o[7]=o[0];o[8]=o[1];return;}
 Raster grid;
 for(const auto&r:v){
    double w=r.w[k];
    if(w<top*.0001)continue;
    double a=(r.c-c)/g+Raster::N*.5,b=(r.s-s)/g;
    grid.add(a-b,a+b,r.s/g,w*(k?.75:.50));
    grid.add(a-b,a+b,.5*r.s/g,w*(k?.25:.50));
 }
 grid.best(c,s,g,o[6]);o[7]=c;o[8]=s;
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
 vector<Particle> v;v.reserve((M+1)*12);
 for(int i=0;i<n;i++, y+=10,z+=7,values+=(M+1)*7,out+=70){
   v.clear();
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
   double tilt=1./(1.+sq(linear/2)), sel=1./(1.+sq(linear/.65));
   auto row=[&](double c,const Axis &a,double e,double s,double curve,double cell){
    if(e>cut||a.umax<1e-14)return;
    Fact q(y,a);
    double mode=4*sq(sin(s/9)),du=sqrt(e/max(.04,curve)/8.);
    double lo=max(0.,mode-4.4*du),hi=min(a.umax,mode+4.4*du);
    if(lo>=hi)return;
    int count=lo<du?21:9;
    for(int j=0;j<count;++j){
     double f=(j+.5)/count;
     double u=lo+(hi-lo)*(count==21?f*sq(f):f);
     double step=cell*(hi-lo)/count*(count==21?3*sq(f):1);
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
     double prior=1./(1+sq(p8(half/.83)));
     double p=step*p8(best/er)*prior*1.5/max(.55,H-half)/(u*gram*(strong+hw)*(weak+.25*hw+strong*.000038));
     double radius=er/(weak+.25*hw+1e-30);
     double disk=1./((1+p4(1.60e-6/radius))*(1+p4(radius/.0038)));
     double bal=(weak+hw)/(strong+hw);
     double shape=exp(clamp((1.5-kurt(y,a,t,x,b,er))*2.5,-8.,1.5));
     double rd=p*(.0001+disk)*shape;
     double R=sqrt((weak+hw)/er);
     double mass[5]={
        p*half,rd*pow(half,.10+.65*tilt)*pow(R,.30),
        rd*pow(half,.15+tilt)*pow(R,.75*sel),rd*half,
        p*bal*sqrt(bal)*half};
     v.push_back({c,half,{mass[0],mass[1],mass[2],mass[3],mass[4]},ph});
     for(int k=0;k<5;k++){mom[k].add(c,half,ph,mass[k]);mx[k]=max(mx[k],mass[k]);}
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
    constexpr int N=28;
    for(int j=0;j<N;j++){
        double f=(j+.5)/N;double pos=base+rad*sq(f)*f;
        Axis ax0(pos);auto sol=point(y,pos,ax0);
        row(pos,ax0,sol.e,sol.s,sol.curve,3*sq(f)*abs(rad)/(N*grid));
    }
   }
   out[9]=linear;out[10]=curved;out[11]=base;
   if(v.empty()||mom[0].m==0){
    for(int k=0;k<5;k++){
     double*o=out+14*k;for(int j=0;j<14;j++)if(k>0||j<9||j>11)o[j]=0.;
     o[0]=o[7]=z[1];o[1]=o[8]=z[2];o[6]=1.e-14;
    }
    continue;
   }
   for(int k=0;k<5;k++){
    double *o=out+14*k;
    mom[k].dump(o);
    double a=0,b=0,m=0;
    for(const auto& r:v){
     double w=r.w[k]/r.s;
     a+=r.c*w;b+=r.s*w;m+=w;
    }
    o[7]=a/m;o[8]=b/m;
    o[13]=mx[k]/mom[k].m;
    if(k>0)for(int j=9;j<13;j++) o[j]=0;
    if(k!=4)vote(v,k,o,mx[k]);
   }
 }
}
