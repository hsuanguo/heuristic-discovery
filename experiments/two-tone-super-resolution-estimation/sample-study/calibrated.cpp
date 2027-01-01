#include "fit.cpp"
constexpr Z I(0.,1.);
struct Pair { Z a,b;double x,y; };
struct Stats{Pair par;double score,rms,maxe;};
struct Fit {
    int n;vector<Z> z;double dt,t0,mu,A,s,d,sgap;
    Fit(int N):n(N),z(n),dt(2*M_PI/n),t0(-dt*(n-1)/2){}
    // Demodulate at a local phase slope. Rotate the midpoint to real A.
    // For weak coefficient s+i*p and signed separation g, ideally
    // P=-g*p, K=g*g*s*(1-s/A). Eliminate p via s*s+p*p=1.
    void init(const Z* y){
        Z v=0;
        for(int j=1;j<n;j++)v+=y[j]*conj(y[j-1]);
        mu=arg(v)/dt;
        double S1=0,S2=0;
        for(int j=0;j<n;j++){double t=t0+dt*j;S1+=t*t;S2+=t*t*t*t;}
        Z a=0,b=0,c=0;
        for(int k=0;k<3;k++){
            Z ph=polar(1.,-mu*t0),df=polar(1.,-mu*dt);
            a=b=c=0;
            for(int j=0;j<n;j++,ph*=df){
                double t=t0+j*dt;z[j]=y[j]*ph;
                a+=z[j];b+=z[j]*t;c+=z[j]*t*t;
            }
            c=(c-a*(S1/n))/(S2-S1*S1/n);a=(a-c*S1)/double(n);b/=S1;
            if(k<2)mu+=clamp(imag(b/a),-.30,.30);
        }
        A=abs(a);
        auto rot=conj(a)/A;for(auto& m:z)m*=rot;
        double P=real(b*rot),K=-2*real(c*rot),V=P*P;
        double rad=sqrt(max(0.,V*V+4*K*(K-V/A)));
        s=clamp(2*K/(V+rad),-1.,1.);
        d=sqrt(clamp(V+K*s/(1.-s/A),.000001,1.0));
        sgap=P;
    }
    Pair start(double sign){
        double g=sign*d;
        Z b=Z(s,-sgap/g);b/=abs(b);
        double x=-s*g/A;
        return {A-b,b,x,x+g};
    }
    // Linearize the two-tone model using total amplitude, weak phase,
    // then strong/weak frequency. Four LS steps, then damped IRLS.
    Stats optimize(Pair p,int power,int iters,double factor){
        Stats best{};best.score=1e250;best.par=p;
        for(int k=0;k<iters;k++){
            double G[5][6]={};
            Z h=polar(1.,t0*p.x),w=polar(1.,t0*p.y);
            Z dh=polar(1.,dt*p.x),dw=polar(1.,dt*p.y);
            int pw=k<4?1:power;
            double score=0,rms=0,maxe=0;
            for(int j=0;j<n;j++,h*=dh,w*=dw){
                Z r=z[j]-p.a*h-p.b*w;
                double e=norm(r),t=t0+dt*j;
                double wt=1.;for(int l=1;l<pw;l++)wt*=e;
                rms+=e;maxe=max(maxe,e);score+=wt*e;
                Z v[5]={h,I*h,I*p.b*(w-h),I*t*p.a*h,I*t*p.b*w};
                for(int m=0;m<5;m++){
                    double gr=wt*inner(v[m],r);
                    G[m][5]+=gr;
                    for(int l=m;l<5;l++)G[m][l]+=wt*inner(v[m],v[l]);
                }
            }
            if(k>=4&&score<best.score)best={p,score,rms,maxe};
            if(k+1==iters)break;
            for(int i=0;i<5;i++)for(int j=0;j<i;j++)G[i][j]=G[j][i];
            for(int i=0;i<5;i++){
                if(!(G[i][i]>0))return best;
                for(int j=i+1;j<5;j++){
                    double v=G[j][i]/G[i][i];
                    for(int m=i+1;m<=5;m++)G[j][m]-=v*G[i][m];
                }
            }
            double da[5];for(int i=4;i>=0;i--){
                double r=G[i][5];for(int j=i+1;j<5;j++)r-=G[i][j]*da[j];da[i]=r/G[i][i];
            }
            double amp=min({k<4?1.:factor/pw,.4/abs(da[2]),.12/abs(da[3]),.12/abs(da[4])});
            if((p.y-p.x)*(da[4]-da[3])<0)amp=min(amp,.4*abs((p.y-p.x)/(da[4]-da[3])));
            Z sum=p.a+p.b+amp*Z(da[0],da[1]);
            p.b*=polar(1.,amp*da[2]);p.a=sum-p.b;
            p.x+=amp*da[3];p.y+=amp*da[4];
        }
        return best;
    }
};

// Integrate in local Jacobian-whitened coordinates using a fixed
// scrambled Sobol rule. The disk-noise radius is integrated out.
double quad(Fit &f,Pair p,const double *node,int count,double scale,double base,double* out){
    int n=f.n;double L[5][5]={};
    for(int j=0;j<n;j++){
        double t=f.t0+j*f.dt;
        Z h=polar(1.,p.x*t),w=polar(1.,p.y*t);
        Z v[5]={h,I*h,I*p.b*(w-h),I*t*p.a*h,I*t*p.b*w};
        for (int m=0;m<5;m++)for(int l=0;l<=m;l++)L[m][l]+=inner(v[m],v[l]);
    }
    double su=0;
    for(int m=0;m<5;m++){
        for(int l=0;l<=m;l++){
            for(int k=0;k<l;k++)L[m][l]-=L[m][k]*L[l][k];
            if(m==l){
                if(!(L[m][l]>1.e-14))return 0.;
                L[m][l]=sqrt(L[m][l]);su-=log(L[m][l]);
            }else L[m][l]/=L[l][l];
        }
    }
    double total=0;
    for(int k=0;k<count;k++,node+=6,out+=3){
        double delta[5];
        for(int l=4;l>=0;l--){
            double r=node[l]*scale;
            for(int q=l+1;q<5;q++)r-=delta[q]*L[q][l];
            delta[l]=r/L[l][l];
        }
        Z b=p.b*polar(1.,delta[2]),a=p.a+p.b-b+Z(delta[0],delta[1]);
        double x=p.x+delta[3],y=p.y+delta[4],dist=abs(y-x);
        out[0]=min(x,y);out[1]=max(x,y);out[2]=0.;
        if(abs(a)<1.||abs(a)>115.||(x-y)*(p.x-p.y)<0)continue;
        Z h=a*polar(1.,x*f.t0),w=b*polar(1.,y*f.t0),dh=polar(1.,x*f.dt),dw=polar(1.,y*f.dt);
        double e=.002*.002;
        for(int j=0;j<n;j++,h*=dh,w*=dw)e=max(e,norm(f.z[j]-h-w));
        if(e>=.01)continue;
        double mass=exp(-n*log(e/base)+node[5]+su)*(1-pow(e/.01,n))/(norm(a)*dist);
        out[2]=mass;
        total+=mass;
    }
    return total;
}
extern "C" void full(int m,int n,const Z*y,const double*nodes,int count,double*out){
    Fit f(n);vector<double> draws(6*count);
    for(int i=0;i<m;i++,y+=n,out+=2){
        f.init(y);
        Stats ss[2];double score[2],x[2],h[2],mass[2]={};
        for(int k=0;k<2;k++){
            ss[k]=f.optimize(f.start(k?1.:-1.),9,30,1.);
            score[k]=pow(ss[k].score/n,1./18);
            auto p=ss[k].par;
            x[k]=(p.x+p.y)*.5;h[k]=abs(p.x-p.y)*.5;
        }
        int idx=score[1]<score[0];
        double mid=x[idx],half=h[idx];
        if(score[1-idx]<1.11*score[idx] && score[idx]>0){
            double scale=score[idx]*1.12;
            for(int k=0;k<2;k++){
                double* rows=draws.data()+3*count*k;
                fill(rows,rows+3*count,0.);
                quad(f,ss[k].par,nodes,count,.29*scale,scale*scale,rows);
                for(int j=0;j<count;j++,rows+=3){
                    double g=rows[1]-rows[0];
                    rows[2]*=g*g*g; // empirical separation tilt
                    mass[k]+=rows[2];
                }
            }
            if(mass[0]+mass[1]>0 && isfinite(mass[0]+mass[1])){
                idx=mass[1]>mass[0];mid=x[idx];half=h[idx];
                double best=1.05*mass[idx],c=(x[0]+x[1])*.5;
                // A single pair may cover both branches near equal phase.
                for(double fac:{1.,.975,1.025,.95,1.05,.925,1.075,.9,1.1}){
                    double h0=(h[0]+h[1])*.5*fac,weight=0.;
                    for(int j=0;j<6*count;j+=3){
                        double v=draws[j],w=draws[j+1];
                        if(max(abs(v-c+h0),abs(w-c-h0))<(w-v)*.5)weight+=draws[j+2];
                    }
                    if(weight>best){best=weight;mid=c;half=h0;}
                }
            }
        }
        out[0]=(f.mu+mid-half)/n;out[1]=(f.mu+mid+half)/n;
    }
}
