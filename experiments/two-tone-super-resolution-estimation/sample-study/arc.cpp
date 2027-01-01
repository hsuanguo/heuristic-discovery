#include "fit.cpp"
struct Atom {double c,h,w;};
// Discrete coverage of the overlapping tolerance rectangles.
template<int L=39>
void decide(vector<Atom>& v,double* out){
    double top=0., mass=0., x=0.,z=0.;
    for(auto a:v) top=max(top,a.w);
    for(auto a:v)if(a.w>top*.0002){
        mass+=a.w;x+=a.w*a.c/a.h;z+=a.w/a.h;
    }
    if(!(mass>0))return;
    x/=z;double unit=mass/z;
    double grid[L+1][L+1]={};
    double dx=2.6*unit/(L/2),base=x-dx*(L/2);
    auto idx=[&](double t){return clamp(int(ceil((t-base)/dx)),0,L);};
    for(auto a:v)if(a.w>top*.0002){
        int l=idx(a.c-2*a.h),m=idx(a.c),r=idx(a.c+2*a.h);
        grid[l][m]+=a.w;grid[l][r]-=a.w;grid[m][m]-=a.w;grid[m][r]+=a.w;
    }
    double mx=0;
    for(int i=0;i<L;i++){
        double row=0.;
        for(int j=0;j<L;j++){
            row+=grid[i][j];grid[i][j]=row+(i?grid[i-1][j]:0);
            mx=max(mx,grid[i][j]);
        }
    }
    if(!(mx>0))return;
    double w=0,p=0,q=0;
    for(int i=0;i<L;i++)for(int j=i+1;j<L;j++){
        double a=max(0.,grid[i][j]/mx-.975); a*=a;w+=a;p+=a*i;q+=a*j;
    }
    if(w>0){out[0]=base+dx*p/w;out[1]=base+dx*q/w;}
}
struct Local {
    int n;vector<Row> a;
    vector<Z> carrier; vector<double> wt; vector<Atom> v;
    double c,u,sigma,g,su,radius,mu;
    Z A,B;
    G geom;
    Local(int N):n(N),a(n),carrier(n),wt(n){v.reserve(400);}
    void build(){
        double dt=2*M_PI/n, t0=-dt*(n-1)*.5;
        Z f=polar(1.,-t0*c),df=polar(1.,-dt*c);
        // trig or hyperbolic recurrence in a basis regular at u=0
        double h=sqrt(abs(u)),p,q,dp,dq;
        if(u>=0){p=cos(t0*h);q=sin(t0*h)/h;dp=cos(dt*h);dq=sin(dt*h)/h;}
        else{p=cosh(t0*h);q=sinh(t0*h)/h;dp=cosh(dt*h);dq=sinh(dt*h)/h;}
        for(int j=0;j<n;j++){
            double t=t0+dt*j;
            a[j]={p,q,-.5*t*q,(t*p-q)*(.5/u),f*carrier[j]};
            f*=df;double pn=p*dp-u*q*dq;q=q*dp+p*dq;p=pn;
        }
    }
    bool fitmodel(const Z* y,double left,double right,int steps){
        Z angle=0;
        for(int j=1;j<n;j++)angle+=y[j]*conj(y[j-1]);
        mu=arg(angle)*n/(2*M_PI);
        Z f=polar(1.,arg(angle)*(n-1)*.5),df=polar(1.,-arg(angle));
        for(int j=0;j<n;j++,f*=df)carrier[j]=f*y[j];
        c=(left+right)*n*.5-mu;u=pow((right-left)*n*.5,2);
        // Preserve a well-resolved pair when the weaker tone is
        // large compared with the least-squares residual.
        if(u>.20*.20){
            build();G z;for(auto& b:a)z.add(1.,b);
            Z a0=z.yp/z.pp,b0=z.yq/z.qq;double h=sqrt(u);
            double weak=.5*min(abs(a0+Z(0,1)*b0/h),abs(a0-Z(0,1)*b0/h));
            double res=0.;for(auto& b:a)res+=norm(b.z-b.p*a0-b.q*b0);
            if(weak*weak*n>36*res)return false;
        }
        if(abs(c)>.45||u>.45*.45){c=0;u=.000001;}
        u=max(1.e-7,u);
        double dc,du,best=1e200,bc=c,bu=u;
        for(int k=0;k<6;k++){
            build(); G z;for(auto& a0:a) z.add(1.,a0);
            if(!z.step(u,A,B,dc,du))return false;
            double score=-inner(A,z.yp)-inner(B,z.yq);
            if(score>=best)break;
            best=score;bc=c;bu=u;
            c=clamp(c+dc,-.7,.7);u=clamp(u+du+dc*dc,-.18,.48);
            if(abs(u)<1.e-7)u=1.e-7;
            if(abs(dc)+abs(du)<1.e-8)break;
        }
        c=bc;u=bu;build();
        G z;for(auto& a0:a)z.add(1.,a0);
        if(!z.step(u,A,B,dc,du))return false;
        Z Ab=A,Bb=B;best=1.e200;
        for(int k=0;k<=steps;k++){
            G w;double score=0;
            for(int j=0;j<n;j++){
                auto& r=a[j];double e=norm(r.z-r.p*A-r.q*B);
                double wgt=e*e;wgt*=wgt;
                wt[j]=wgt;
                score+=wgt*e; w.add(wgt,r);
            }
            if(score<best){best=score;bc=c;bu=u;Ab=A;Bb=B;}
            if(k==steps)break;
            Z aa,bb;
            if(!w.step(u,aa,bb,dc,du))break;
            double s=.20;
            c=clamp(c+s*dc,-.7,.7);u=clamp(u+s*du+s*s*dc*dc,-.18,.48);
            if(abs(u)<1.e-7)u=1.e-7;
            build();
            double pp=0,qq=0,pq=0; Z yp=0.,yq=0.;
            for(int j=0;j<n;j++){
                auto& r=a[j];double t=wt[j];
                pp+=t*r.p*r.p;qq+=t*r.q*r.q;pq+=t*r.p*r.q;
                yp+=t*r.p*r.z;yq+=t*r.q*r.z;
            }
            double d=pp*qq-pq*pq;if(!(d>1.e-12*pp*qq))break;
            A+=(qq*yp-pq*yq)/d-aa+(aa-A)*s;
            B+=(pp*yq-pq*yp)/d-bb+(bb-B)*s;
        }
        A=Ab;B=Bb;c=bc;u=bu;build();
        G m;double e=0.;
        for(auto& b:a){m.add(1.,b);e+=norm(b.z-b.p*A-b.q*B);}
        radius=sqrt(2*e/(n-2.));
        Z X=Z(0,-2)*B,Y=Z(0,2*u)*A;
        m.vv-=m.vp*m.vp/m.pp; m.ww-=m.wq*m.wq/m.qq;
        double cc=norm(X)*m.vv+norm(Y)*m.ww,uu=norm(A)*m.vv+norm(B)*m.ww;
        double cu=inner(X,A)*m.vv+inner(Y,B)*m.ww;
        g=-cu/uu;
        double den=cc+g*cu;
        if(!(den>0&&uu>0))return false;
        sigma=.5*radius/sqrt(den);su=.5*radius/sqrt(uu);geom=m;return true;
    }
    int quadrature(double* out){
        constexpr double width=.86,maxnoise=.10,ratio=115.;
        int nr=24,ny=5;v.clear();
        auto& m=geom;
        // A center shift dc bends the squared half-gap by dc^2.
        // Integrate with a Gaussian local weight; this is not an exact posterior.
        double maxc=min(.65,sigma*width*3.5);
        for(int i=-nr;i<=nr;i++){
            double x=double(i)/nr;
            double dc=x*(.4+.6*x*x)*maxc;
            double a=dc/(sigma*width),w0=exp(-.5*a*a)*(.4+1.8*x*x);
            for(int j=-ny;j<=ny;j++){
                double t=j*.60;
                double du=g*dc+su*width*t;
                double u1=u+du+dc*dc;
                if(u1<=0||u1>.65*.65)continue;
                double h=sqrt(u1);
                Z A1=A-(du*A-Z(0,2)*B*dc)*(m.vp/m.pp);
                Z B1=B-(du*B+Z(0,2*u)*A*dc)*(m.wq/m.qq)-Z(0,dc)*A1;
                double mx=abs(A1*h+Z(0,1)*B1),mn=abs(A1*h-Z(0,1)*B1);
                if(mx<mn)swap(mx,mn);
                double weak=mn/(2*h);
                if(weak*maxnoise<radius||weak*.002>radius||mx>ratio*mn)continue;
                double w2=h*h;double weight=w0*exp(-.5*t*t)/(mn*mn*mx*mx);
                weight*=w2*h; // empirical gap weighting for the two-hit objective
                v.push_back({c+dc,h,weight});
            }
        }
        if(v.empty())return 0;
        double dst[2]={0,0};decide(v,dst);
        if(dst[0]<dst[1]){out[0]=(mu+dst[0])/n;out[1]=(mu+dst[1])/n;}
        return v.size();
    }
};
extern "C" void predict(int m,int n,const Z* y,const double* base,double* ans,double* diag,int steps){
 Local a(n);
 for(int j=0;j<m;j++,base+=2,y+=n,diag+=8,ans+=2){
    bool ok=a.fitmodel(y,*base,base[1],steps);
    if(ok){diag[0]=a.c;diag[1]=a.u;diag[2]=a.sigma;diag[3]=a.su;diag[4]=a.g;diag[5]=a.radius;diag[6]=a.mu;}
    ans[0]=base[0];ans[1]=base[1];
    if(ok)diag[7]=a.quadrature(ans);
 }
}
