#include <cmath>
#include <algorithm>
#include <vector>
using namespace std;
constexpr double pi=3.14159265358979323846;
inline double sq(double x){return x*x;}
inline double e8(double x){x*=x;x*=x;return x*x;}
extern "C" void multi(int N,int R,int K,const double* re,const double* im,double* out){
    vector<double>P(K);
    for(int row=0;row<N;row++,re+=K,im+=K,out+=8){
        for(int k=0;k<K;k++)P[k]=sq(re[k])+sq(im[k]);
        double best=10;int l=-1,r=-1;
        double L=0,S=0,D=0,W=0,T=0,U=0;
        for(int j=1;j<K;j++){
            double angle=pi*j/R,rho=sin(angle)/(10*sin(angle/10));
            double ga=.5/(1+rho),gb=.5/(1-rho),ig=1/(1-rho*rho);
            double v=2,x=0,y=0,z=0,a1=0,b1=0,c1=0;
            #pragma omp simd reduction(+:x,y,z,a1,b1,c1) reduction(min:v)
            for(int i=0;i<K-j;i++){
                double a=(sq(re[i]+re[i+j])+sq(im[i]+im[i+j]))*ga;
                double b=(sq(re[i]-re[i+j])+sq(im[i]-im[i+j]))*gb;
                double e=max(1.e-14,1-a-b); v=min(v,e);
                double h=2*(a*ga+b*gb)+.5*e*ig;
                double q=max(1.-sq((P[i]-P[i+j])*ig/h),1.e-15);
                double w0=e8(.001/e)*ig/(h*h),w=w0/(q*(1.+e8(.24/q)));
                x+=w;y+=w*i;z+=w*j;a1+=w0;b1+=w0*i;c1+=w0*j;
            }
            L+=y;S+=x;D+=z;W+=a1;T+=b1;U+=c1;
            if(v<best){
                best=2;
                for(int i=0;i<K-j;i++){
                    double a=(sq(re[i]+re[i+j])+sq(im[i]+im[i+j]))*ga;
                    double b=(sq(re[i]-re[i+j])+sq(im[i]-im[i+j]))*gb;
                    double e=1-a-b;if(e<best){best=e;l=i;r=i+j;}
                }
            }
        }
        double u=pi/(K-1),m=(K-1)*.5;
        out[0]=(l-m)*u;out[1]=(r-m)*u;
        out[2]=(L/S-m)*u;out[3]=((L+D)/S-m)*u;
        out[4]=(T/W-m)*u;out[5]=((T+U)/W-m)*u;
        out[6]=S/W;out[7]=best;
    }
}
