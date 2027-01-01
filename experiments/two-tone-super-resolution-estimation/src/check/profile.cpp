// N=10. Profile a two-tone fit in centroid and u=4sin^2(half-gap/9).
// For odd k, cos(kx)/cos(x), sin(kx)/sin(x) are degree <=4 in u.
// Thus the conditional projection only needs small real polynomials.
#include <cmath>
#include <algorithm>
#include <complex>
#include <vector>
using namespace std;
using Z=complex<double>;
constexpr double pi=3.14159265358979323846, H=pi/2;
inline double sq(double x){return x*x;}
inline double dot(Z x,Z y){return x.real()*y.real()+x.imag()*y.imag();}
struct Jet{double a,b,c;};
struct Col{Z p[5];double d[9];};
struct Sol{double e,c,u,h,q,s,curve,phase;};
struct System{
    double coeff[2][5][5]{},den[2][9]{};
    System(){
        for(int k=0;k<2;k++){
            auto& m=coeff[k];m[0][0]=1;m[1][0]=1+2*k;m[1][1]=-1;
            for(int i=2;i<5;i++)for(int j=0;j<=i;j++)
                m[i][j]=2*m[i-1][j]-m[i-2][j]-(j?m[i-1][j-1]:0.);
            for(int i=0;i<5;i++)for(int j=0;j<=i;j++)for(int l=0;l<=i;l++)den[k][j+l]+=2*m[i][j]*m[i][l];
        }
    }
} sys;
struct Eval{Z z;double d,e,g,h;};
inline Eval proj(const Z *p,const double *d,double x){
    Z z=p[4],g=0,h=0;
    for(int i=3;i>=0;i--){h=h*x+g;g=g*x+z;z=z*x+p[i];}
    double a=d[8],b=0,c=0;
    for(int i=7;i>=0;i--){c=c*x+b;b=b*x+a;a=a*x+d[i];}
    double inv=1/a,f=norm(z)*inv,fp=(2*dot(g,z)-f*b)*inv;
    return {z,inv,f,fp,2*inv*(norm(g)+2*dot(z,h)-fp*b-f*c)};
}
struct Axis {
    Z x[5];double umax;
    Axis(double center){
        double u=center/9;Z a=Z(cos(u),-sin(u)),r=a*a;
        for(auto &v:x){v=a;a*=r;}
        umax=4*sq(sin((H-abs(center))/9));
    }
};
Sol point(const Z* y,double c,const Axis& ax){
    Z p[2][5]={};
    for(int i=0;i<5;i++){
        Z l=y[4-i]*conj(ax.x[i]),r=y[5+i]*ax.x[i];
        for(int j=0;j<=i;j++){
            p[0][j]+=(r+l)*sys.coeff[0][i][j];
            p[1][j]+=(r-l)*sys.coeff[1][i][j];
        }
    }
    double u=0.,err=1.,curve=0;Eval a,b;
    for(int j=0;j<8;j++){
        a=proj(p[0],sys.den[0],u);b=proj(p[1],sys.den[1],u);
        err=max(1.e-14,1.-a.e-b.e);curve=-(a.h+b.h);
        double g=a.g+b.g;
        double next=clamp(u+g/max(1.e-8,curve),0.,ax.umax);
        if(j==7||abs(next-u)<1e-13)break;
        u=next;
    }
    double t=max(1e-14,u*.25);
    Z x=a.z*(a.d/sqrt(1-t)),w=b.z*(b.d/sqrt(t));
    Z v=Z(w.imag(),-w.real());
    double gg=(1-t)*t/(25*a.d*b.d);
    double h=5*(norm(x)+norm(v))+.5*err/max(gg,1e-15);
    double q=max(1.e-15,1-sq(10*dot(x,v)/h));
    double phase=2*abs((x*conj(v)).imag())/max(1.e-20,abs(x+v)*abs(x-v));
    return {err,c,u,h,q,9*asin(sqrt(t)),curve,phase};
}
extern "C" void profile(int n,const Z* y,int M,double* output,double* sample){
    vector<Axis> ax;vector<Sol> coarse(M+1);double step=pi/M;
    for(int j=0;j<=M;j++)ax.emplace_back(j*step-H);
    auto put=[](const Sol& b,double* v){
        v[0]=b.e;v[1]=b.c;v[2]=b.s;v[3]=b.h;v[4]=b.q;v[5]=b.curve;v[6]=b.phase;
    };
    for(int i=0;i<n;i++,y+=10,output+=7,sample+=(M+1)*7){
        for(int j=0;j<=M;j++){
            coarse[j]=point(y,j*step-H,ax[j]);
            put(coarse[j],sample+7*j);
        }
        Sol best=coarse[0];
        for(int j=1;j<M;j++){
            if(coarse[j].e>coarse[j-1].e||coarse[j].e>coarse[j+1].e)continue;
            if(coarse[j].e<best.e)best=coarse[j];
            double l=(j-1)*step-H,r=(j+1)*step-H;
            constexpr double g=.3819660112501051;
            double x=l+g*(r-l),z=r-g*(r-l);
            Sol a=point(y,x,Axis(x)),b=point(y,z,Axis(z));
            for(int it=0;it<26;it++){
                if(a.e<b.e){r=z;z=x;b=a;x=l+g*(r-l);a=point(y,x,Axis(x));}
                else{l=x;x=z;a=b;z=r-g*(r-l);b=point(y,z,Axis(z));}
            }
            if(a.e<best.e)best=a;
            if(b.e<best.e)best=b;
        }
        if(coarse[M].e<best.e)best=coarse[M];
        put(best,output);
    }
}
