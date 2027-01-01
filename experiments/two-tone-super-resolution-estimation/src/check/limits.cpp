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
#include "overlap.hpp"
#include <array>
#include <cstdint>
#include <stdexcept>
using cover::Pair;
struct Atom {
    double c,h,t,er,dx,db,jac,proposal,post;
    Z x,b;
};
struct Row{double c,step;bool truth;};
struct Truth{double c,h; Z x,b;};
struct Latent{double M,v; Z ex,eb;};
double frac(double x){return x-floor(x);}
inline Z phase(Z x){double u=abs(x);return u>0?x/u:Z(1,0);}
inline double marginal(const Z*y,const Axis &ax,const Atom& a,Z x,Z b,double M,double &cv) {
    double A=2.5*norm(x+b),B=2.5*norm(x-b),weak=min(A,B),strong=max(A,B);
    if(weak*13225<strong||weak<=1.e-80)return 0;
    double t=a.t,cx=sqrt(1.-t),sn=sqrt(t),c2=1.-2.*t,s2=2*cx*sn;
    double m=weak*4e-6;Z ib=Z(-b.imag(),b.real());
    for(int i=0;i<5;i++){
      Z l=y[4-i]*conj(ax.x[i]),r=y[5+i]*ax.x[i];
      Z p=x*cx,q=ib*sn;
      m=max(m,10*max(norm(r-p-q),norm(l-p+q)));
      double cn=cx*c2-sn*s2;sn=sn*c2+cx*s2;cx=cn;
    }
    if(m>=weak*.01)return 0.;
    // M=|delta|^2. Uniform radial coordinate v=(1-(1+M/k)^-4)^2.
    // Polar measure d^4 delta is proportional to M dM da dphi dpsi.
    constexpr double k=.60;
    double h=a.h;
    double q=p4(2*h)*weak;
    double ph=2*abs((x*conj(b)).imag());
    cv=.18*(m<q)+.22*(m<q/16.)+.21*(m<q/256.)+.09*(2*h>.2)-.14*(6.25*ph*ph < .0625*A*B);
    cv+=.08*((m<4*q)+(m<q)+(m<q*.25))-.05*(m<q/64.)-.19*(m<q/256.)-.1*(6.25*ph*ph<=.25*A*B)*((m<4*q)-(m<q/64.))+.10*(6.25*ph*ph<.0625*A*B)*(m<q/256.)+.05*(strong<9*weak)*(m>=q/64.);
    double r=a.er/m,z=m/(weak*.01),b0=1+M/k;
    double radial=p8(b0)*b0/(1+b0+sq(b0)*(1+b0));
    return sq(r)*p8(r)*(1-sq(z)*p8(z))*a.jac*radial/(A*B);
}
inline double piece(double d){ return d<.03?.975:(d<.075?2.4:3.); }
struct Grid{
    vector<Atom> v;
    vector<Row> rows;
    vector<Pair> pairs;
    int ti=-1;double total=0;
    bool make(const Z*y, const double*z, int M, const Truth&T){
        v.clear();rows.clear();pairs.clear();ti=-1;total=0;
        const double best=z[0],cut=best*16;
        Z h=0.;for(int j=1;j<10;j++)h+=y[j]*conj(y[j-1]);
        double base=anchor(y,clamp(4.5*arg(h),-H,H));
        Axis ax0(base);Z zz=0,slope=0;
        for(int j=0;j<5;j++){
           Z a=y[4-j]*conj(ax0.x[j]),b=y[5+j]*ax0.x[j];
           zz+=a+b;slope+=(b-a)*((2*j+1)/9.);
        }
        double linear=abs(dot(slope,zz))/sqrt((norm(zz)+1e-20)*4.074074074074074*best);
        constexpr int nc=264;
        double span=6.5*pi/M;
        double x0=clamp(base-span,-H,H),x1=clamp(base+span,-H,H);
        // Piecewise-linear interpolation of cubic center knots, shared offset in each cell.
        auto zone=[&](double a,double b,int n,bool cube){
           double l=a;
           for(int j=1;j<=n;j++){
               double f=double(j)/n,r=j==n?b:a+(b-a)*(cube?f*f*f:f);
               if(r!=l) rows.push_back({min(l,r),abs(r-l),false});
               l=r;
           }
        };
        zone(-H,x0,ceil((x0+H)*M*3/pi),false);zone(base,x0,nc,true);zone(base,x1,nc,true);zone(x1,H,ceil((H-x1)*M*3/pi),false);
        int ic=-1;double fc=0;
        for(int j=0;j<int(rows.size());j++){
           auto& r=rows[j];
           if(T.c>=r.c&&T.c<r.c+r.step){ic=j;fc=(T.c-r.c)/r.step;r.truth=true;break;}
        }
        if(ic<0||!(fc>=0&&fc<1))return false;
        double tu=4*sq(sin(T.h/9)),fu=0;
        // First process the true row only to obtain the offset; the proposal never
        // uses which row this is. Generate all rows in the same canonical order.
        for(int j=-1;j<int(rows.size());j++){
            auto row=rows[j==-1?ic:j];double c=row.truth?T.c:row.c+fc*row.step;
            Axis a(c);auto sol=point(y,c,a);
            if(sol.e>cut||a.umax<1e-14){if(j==-1)return false;continue;}
            double mode=sol.u,du=sqrt(sol.e/max(.04,sol.curve)/8.);
            double lo=max(4*sq(sin(.005/9)),mode-6*du),hi=min({a.umax,mode+6*du,4*sq(sin(.825/9))});
            if(lo>=hi){if(j==-1)return false;continue;}
            double pred=4*sq(sin((base-c)/9)),delta=1.55*sqrt(best)*sqrt(0.4+sq(linear));
            double scale=3*sqrt(pred)*max(0.008*sqrt(pred),delta/4.5);
            bool adjust=pred>1e-12&&scale<(hi-lo)*.4&&pred>lo&&pred<hi;
            double l0=adjust?atan((lo-pred)/scale):0,h0=adjust?atan((hi-pred)/scale):1;
            bool cube=lo<du;
            int n=adjust?128:(cube?128:42);
            auto bound=[&](double f){
                if(f==0.)return lo;if(f==1.)return hi;
                if(adjust)return pred+scale*tan(l0+(h0-l0)*f);
                return lo+(hi-lo)*(cube?f*f*f:f);
            };
            if(j==-1&&(tu<lo||tu>=hi))return false;
            Fact q(y,a);
            double l=lo;
            for(int k=0;k<n;k++){
                double r=bound((k+1.)/n),step=r-l,L=l;l=r;
                bool tr=row.truth&&tu>=L&&tu<r;
                if(j==-1){if(tr)fu=frac((tu-L)/step-frac(ic*.6180339887498949));continue;}
                double u=tr?tu:L+step*frac(fu+frac(j*.6180339887498949)),t=.25*u;
                Eval a0=proj(q.p[0],sys.den[0],u),a1=proj(q.p[1],sys.den[1],u);
                double er=max(1.e-14,1.-a0.e-a1.e);
                if(er>cut)continue;
                Z x=a0.z*(a0.d/sqrt(1-t)),w=a1.z*(a1.d/sqrt(t)),b=Z(w.imag(),-w.real());
                double gram=(1-t)*t/(25*a0.d*a1.d);
                double aa=2.5*norm(x+b),bb=2.5*norm(x-b);
                double strong=max(aa,bb),weak=min(aa,bb),hw=er/(8.*gram);
                double half=tr?T.h:9*asin(sqrt(t));
                double jac=row.step*step*tan(half/9)/(half/9)/(u*(H-half))*p8(best/er)/gram*piece(2*half);
                double radius=er/(weak+.25*hw+1e-30);
                double disk=1./((1+p4(1.6e-6/radius))*(1+p4(radius/.0038)));
                double shape=exp(clamp((1.5-kurt(y,a,t,x,b,er))*2.5,-8.,1.5));
                double prop=jac*(.0001+disk)*shape/((strong+hw)*(weak+.25*hw+strong*.000038));
                if(tr)ti=v.size();
                v.push_back({c,half,t,er,sqrt(er*a0.d/(1-t)),sqrt(er*a1.d/t),jac/prop,prop,0,x,b});
                total+=prop;
            }
        }
        return ti>=0&&total>0;
    }
    array<double,8> solve(const Z*y,const double*z,int M,int K,const Truth&T,double aux,const vector<Z>&roots){
        const array<double,8> failure={1.,0.,1.,0.,-.24,1.,0.,1.};
        if(!make(y,z,M,T))return failure;
        Atom&a=v[ti];
        Z u=(T.x-a.x)/a.dx,b=(T.b-a.b)/a.db;
        double m=norm(u)+norm(b),p=norm(u)/m,rad=sq(1-1/p4(1+m/.60));
        if(!(m>0&&rad<1.&&rad>0.&&p>0&&p<1))return failure;
        Z u0=phase(u),b0=phase(b);
        double pre=0;for(int j=0;j<ti;j++)pre+=v[j].proposal;
        double x0=K*((pre+aux*a.proposal)/total);
        int ix=int(x0);double offset=x0-ix;
        if(ix<0||ix>=K)return failure;
        constexpr double g=1.1673039782614187;
        auto step=[&](double mult){return int(mult*K*.5)*2+1;};
        int i1=step(1/g),i2=step(1/sq(g)),i3=step(g/p4(g)),i4=step(1/p4(g));
        double weighted=0;double den=0,den2=0,acc=0,mx=0; int count=0;bool truth=false;
        double invK=1./K,unit=total*invK;int k=0;
        for(int j=0;j<int(v.size());j++){
            Atom&e=v[j];acc+=e.proposal;
            if(k>=K||(k+offset)*unit>=acc)continue;
            Axis ax(e.c);double w=0;
            while(k<K&&(k+offset)*unit<acc){
                int r=(k-ix)&(K-1);k++;
                double value,cv=0;
                if(r==0){
                    if(j!=ti)return failure;
                    value=marginal(y,ax,e,T.x,T.b,m,cv);
                    if(!(value>0))return failure;
                    truth=true;
                }else{
                    auto shift=[&](int q){return (unsigned(r)*unsigned(q))&unsigned(K-1);};
                    double R=frac(rad+shift(i1)*invK),P=frac(p+shift(i2)*invK);
                    if(!(R>0&&R<1))return failure;
                    double mm=.60*(1/sqrt(sqrt(1-sqrt(R)))-1.);
                    Z x=e.x+e.dx*sqrt(mm*P)*(u0*roots[shift(i3)]),d=e.b+e.db*sqrt(mm*(1-P))*(b0*roots[shift(i4)]);
                    value=marginal(y,ax,e,x,d,mm,cv);
                }
                w+=value;weighted+=cv*value;den2+=sq(value);count+=value>0;
            }
            if(w>0){
                den+=w;mx=max(mx,w);
                pairs.push_back({e.c-e.h,e.c+e.h,w});
            }
        }
        if(k!=K||!truth||!(den>0&&isfinite(den)))return failure;
        auto best=cover::solve(pairs);
        double hmax=min(1.,best.score/den+1e-10);
        return {hmax,sq(den)/den2,mx/den,double(count),weighted/den,0.,best.lo,best.hi};
    }
};
extern "C" void bound(int n,const Z*y,const double*z,int M,int K,const double*truth,double*out){
    vector<Z> roots(K);for(int k=0;k<K;k++)roots[k]=polar(1.,2*pi*k/K);
    Grid grid;
    for(int i=0;i<n;i++,y+=10,z+=7,truth+=7,out+=8){
        Truth t{truth[0],truth[1],{truth[2],truth[3]},{truth[4],truth[5]}};
        auto ans=grid.solve(y,z,M,K,t,truth[6],roots);
        copy(ans.begin(),ans.end(),out);
    }
}
