#include "arc.cpp"
struct MC : Local {
 using Local::Local;
 // adaptive disk quadrature
 int evaluate(double* ans,int ns, const double* gdata,int np,const double* options, double wd){
   const double tau=M_PI/sqrt(3.), tb=M_PI*sqrt(.6);
   double h=sqrt(abs(u));
   double ca=u>=0?cos(h*tau):cosh(h*tau),sa=u>=0?sin(h*tau)/h:sinh(h*tau)/h;
   double cb=u>=0?cos(h*tb):cosh(h*tb),sb=u>=0?sin(h*tb)/h:sinh(h*tb)/h;
   double da=wd*.5*radius/sqrt(geom.pp),db=wd*.5*radius/sqrt(geom.qq);
   double dt=2*M_PI/n,t0=-dt*(n-1)*.5;
   struct Pt{double c,h,wt,g;};vector<Pt> vv;vv.reserve(ns/2);
   for(int l=0;l<ns;l++,gdata+=7){
     double dc=gdata[0]*wd*sigma,du=g*dc+gdata[1]*wd*su;
     double u1=u+du+dc*dc;
     if(!(u1>0&&u1<.35))continue;
     double r=sqrt(u1);
     Z a1=(A*(ca*cos(dc*tau))-Z(0,1)*B*(sa*sin(dc*tau)))/cos(r*tau)+Z(gdata[2],gdata[3])*da;
     Z b1=(B*(sb*cos(dc*tb))-Z(0,1)*A*(cb*sin(dc*tb)))*(r/sin(r*tb))+Z(gdata[4],gdata[5])*db;
     double mx=norm(a1*r+Z(0,1)*b1),mn=norm(a1*r-Z(0,1)*b1);
     if(mx<mn)swap(mx,mn);
     double weak2=mn/(4*u1);
     if(weak2*.01<.55*radius*radius||weak2*4.e-6>1.5*radius*radius||mx>115.*115.*mn)continue;
     double pp=cos(t0*r),qq=sin(t0*r)/r,dp=cos(dt*r),dq=sin(dt*r)/r;
     Z f=polar(1.,-t0*dc),df=polar(1.,-dt*dc);
     double max2=weak2*4.e-6;
     double limit=min(weak2*.01,1.52*radius*radius);
     for(int j=0;j<n;j++){
       Z z=a[j].z*f-pp*a1-qq*b1;
       max2=max(max2,norm(z));if(max2>limit)break;
       f*=df;double pn=pp*dp-u1*qq*dq;qq=qq*dp+pp*dq;pp=pn;
     }
     if(max2>=limit)continue;
     double score=exp(-n*log(max2/(radius*radius)))*gdata[6]/(mn*mx);
     vv.push_back({c+dc,r,score,gdata[6]/(mn*mx)});
   }
   if(vv.empty())return 0;
   for(int k=0;k<np;k++,ans+=2){
      double p=options[2*k],q=options[2*k+1];v.clear();
      for(auto t:vv){
        double w=t.wt;
        if(q!=1)w=t.g*pow(t.wt/t.g,q);
        w*=pow(t.h,p);v.push_back({t.c,t.h,w});
      }
      double dst[]={0.,0.};decide(v,dst);
      if(dst[0]<dst[1]){ans[0]=(mu+dst[0])/n;ans[1]=(mu+dst[1])/n;}
   }
   return vv.size();
 }
};
extern "C" void mc(int m,int n,const Z* y,const double* base,double* ans,double* diag,int ns,const double* gdata,int np,const double* options,double wd){
 MC a(n);
 for(int j=0;j<m;j++,base+=2,y+=n,diag++,ans+=np*2){
    bool ok=a.fitmodel(y,*base,base[1],12);
    if(ok)*diag=a.evaluate(ans,ns,gdata,np,options,wd);
 }
}
