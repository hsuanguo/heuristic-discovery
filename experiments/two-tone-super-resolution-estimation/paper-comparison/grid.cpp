// Exhaustive search on a shared location grid. N=10, unit-norm data.
// Exact LS over two free complex gains via the sum and difference columns.
// Soft follows the weights in the independent, unmodified soft.py reference.
#include <cmath>
#include <algorithm>
#include <vector>
using namespace std;
constexpr double pi=3.14159265358979323846;
struct G {double a,b,ig;};
inline G gram(int j,int R){
    double ang=pi*j/R,rho=sin(ang)/(10*sin(ang/10));
    return {.5/(1+rho),.5/(1-rho),1/(1-rho*rho)};
}
inline double sq(double x){return x*x;}
inline double e8(double x){x*=x;x*=x;return x*x;}
struct Sum {double s=0,l=0,r=0;};
template<bool bound> void calc(int N,int R,int K,const double* re,const double* im,double* out){
    int n=bound?K:10*R; // K includes both endpoints on the common support
    vector<G> gs(n+1);
    int J=bound?K-1:R;
    for(int j=1;j<=J;j++) gs[j]=gram(j,R);
    vector<double>X(5*R+16),Y(5*R+16),P(5*R+16);
    for(int idx=0;idx<N;idx++,re+=n,im+=n,out+=6){
        int anchor=0;
        if(!bound){
            double best=2;
            for(int j=1;j<=16;j++){
                G g=gram(j,16);
                for(int i=0;i<160;i++){
                    int u=i*(R/16),v=((i+j)%160)*(R/16);double s=(i+j>=160?-1:1);
                    double e=1-(sq(re[u]+s*re[v])+sq(im[u]+s*im[v]))*g.a
                              -(sq(re[u]-s*re[v])+sq(im[u]-s*im[v]))*g.b;
                    if(e<best){best=e;anchor=(i+(j+1)/2)*(R/16);}
                }
            }
        }
        for(int k=0;k<(bound?n:4*R+1);k++){
            int i=bound?k:(anchor+k-2*R);double s=1;
            if(i<0){s=-1;i+=n;}if(i>=n){s=-1;i-=n;}
            X[k]=re[i]*s;Y[k]=im[i]*s;P[k]=sq(X[k])+sq(Y[k]);
        }
        double best=2,best1=2;int l=0,r=0,l1=0,r1=0;Sum total;
        for(int j=1;j<=J;j++){
            G g=gs[j];int start=bound?0:R/2-j/2,stop=bound?K-j:start+3*R+1;
            double least=2,b=0,c=0,z=0;
            // Slow terms for the Soft weight can be skipped when the
            // residual is large; here the full support is evaluated.
            #pragma omp simd reduction(+:b,c,z) reduction(min:least)
            for(int i=start;i<stop;i++){
                double a=(sq(X[i]+X[i+j])+sq(Y[i]+Y[i+j]))*g.a;
                double t=(sq(X[i]-X[i+j])+sq(Y[i]-Y[i+j]))*g.b;
                double e=max(1e-14,1.-a-t);
                least=min(least,e);
                double h=2*(a*g.a+t*g.b)+.5*e*g.ig;
                double q=max(1.-sq((P[i]-P[i+j])*g.ig/h),1e-15);
                double w=e8(.001/e)*g.ig/(h*h*q*(1.+e8(.24/q)));
                b+=w;c+=w*i;z+=w*(i+j);
            }
            if(least<best){
                double v=2; int winner=0;
                for(int i=start;i<stop;i++){
                    double a=(sq(X[i]+X[i+j])+sq(Y[i]+Y[i+j]))*g.a;
                    double t=(sq(X[i]-X[i+j])+sq(Y[i]-Y[i+j]))*g.b;
                    double e=max(1e-14,1.-a-t);
                    if(e<v){winner=i;v=e;}
                }
                best=least;l=winner;r=winner+j;
                if(j<=R){best1=least;l1=l;r1=r;}
            }
            double f=(!bound && j==R)?.5:1;
            total.s+=b*f;total.l+=c*f;total.r+=z*f;
        }
        double h=bound?-(K-1)/2.:anchor-2*R;
        out[0]=(h+l)/R;out[1]=(h+r)/R;
        out[2]=(h+total.l/total.s)/R;out[3]=(h+total.r/total.s)/R;
        out[4]=(h+l1)/R;out[5]=(h+r1)/R;
    }
}
extern "C" void run(int bound,int N,int R,int K,const double* re,const double* im,double* out){
    if(bound) calc<true>(N,R,K,re,im,out);else calc<false>(N,R,K,re,im,out);
}
