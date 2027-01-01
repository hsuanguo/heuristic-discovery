// Independent area check by slicing at all line intersections.
#define POLY_TEST
#include "polygon.cpp"
#include <vector>
#include <utility>
using ld=long double;
struct line{ld a,b;};
ld sliced(std::vector<line> lower,std::vector<line> upper,ld l,ld h){
    auto all=lower;all.insert(all.end(),upper.begin(),upper.end());
    vector<ld>x{l,h};
    for(auto a:all)for(auto b:all)if(a.a>b.a){
        ld p=(b.b-a.b)/(a.a-b.a);
        if(l<p && p<h)x.push_back(p);
    }
    sort(x.begin(),x.end());
    auto width=[&](ld t){
        ld a=-1e4,b=1e4;
        for(auto u:lower)a=max(a,u.a*t+u.b);
        for(auto u:upper)b=min(b,u.a*t+u.b);
        return max(ld(0),b-a);
    };
    ld area=0,w=width(l);
    for(size_t i=1;i<x.size();i++){
        ld z=width(x[i]);
        area+=(w+z)*(x[i]-x[i-1])*.5L;
        w=z;
    }
    return area;
}
int main(){
    eng.seed(29374819);
    double worst=0,angle_err=0,jac_err=0;
    for(int k=0;k<1000;k++){
        int n=37+k%2;
        double H=.5+113.5*rnd(),T=1.55*rnd(),a=cos(T),s=sin(T);
        double beta=hypot(H+a,s),sigma=.1*exp(-log(50)*rnd());
        auto transform=[](double H,double T){
            return Z(log(hypot(H+cos(T),sin(T))), M_PI-T+atan2(sin(T),H+cos(T)));
        };
        double h=1.e-5;
        Z du=(transform(H+h,T)-transform(H-h,T))/(2*h);
        Z dv=(transform(H,T+h)-transform(H,T-h))/(2*h);
        double jac=abs(imag(conj(du)*dv));
        jac_err=max(jac_err,abs(jac-H/(beta*beta)));
        double left=-.28,right=.35;
        vector<line> lower,upper;
        Poly p;
        for(int j=0;j<n;j++){
            double t=d*(j-.5*(n-1));
            auto v=Z(H+a,-s)+Z(-a,s)*polar(1.,t);
            auto check=Z(H+a*(1-cos(t))-s*sin(t),-a*sin(t)-s*(1-cos(t)));
            assert(abs(v-check)<1e-12);
            auto y=v+polar(sigma*sqrt(rnd()),2*M_PI*rnd());
            double Y=abs(y),R=abs(v);
            double m=arg(y)-arg(v),q=2*asin(sqrt((sigma*sigma-pow(R-Y,2))/(4*R*Y)));
            for(double off:{m-q,m+q})angle_err=max(angle_err,abs(abs(y-v*polar(1.,off))-sigma));
            assert(m-q<=1e-12 && m+q>=-1e-12);
            if(j==0)p.init(left,right,m-q,m+q);
            else{p.clip(j,1,-m+q);p.clip(-j,-1,m+q);}
            lower.push_back({ld(-j),ld(m-q)});upper.push_back({ld(-j),ld(m+q)});
        }
        if(k%2){
            right=(rnd()-.5)*sigma/(H*n*n)*4;
            p.clip(-1,0,right);
        }
        ld ref=sliced(lower,upper,left,right);
        worst=max(worst,double(abs(p.area()-ref)/max(ref,1.e-24L)));
    }
    printf("1000 polygon checks, maximum relative discrepancy %.6g, arc boundary absolute error %.6g, prior Jacobian finite-difference absolute error %.6g\n",worst,angle_err,jac_err);
    assert(worst<1e-6 && angle_err<1e-11 && jac_err<1e-8);
}
