#include "overlap.hpp"
#include <iostream>
#include <random>
#include <cassert>
#include <chrono>
using namespace cover;
double value(const std::vector<Pair>& s, double x,double y) {
    long double sum=0;
    for(auto&p:s){
        long double a=p.lo,b=p.hi;
        double l=(3*a-b)*.5L,c=(a+b)*.5L,r=(3*b-a)*.5L;
        if(l<=x && x<=c && c<=y && y<=r)sum+=p.w;
    }
    return double(sum);
}
void check(std::vector<Pair> s){
    auto ans=solve(s); double best=0;
    for(auto&p:s)for(auto&q:s){
        double x=(3.L*p.lo-p.hi)*.5L, y=((long double)q.lo+q.hi)*.5L;
        best=std::max(best,value(s,x,y));
    }
    auto close=[best](double t){return std::abs(t-best)<=1e-14*best;};
    assert(ans.lo<=ans.hi && ans.score>=best && close(ans.score));
    assert(close(value(s,ans.lo,ans.hi)));
}
int main(){
    check({});check({{1,1,1},{1,1,1},{1,1,0}});
    check({{0,2,1},{2,4,2},{1,3,3}}); // touches on both sides
    check({{-1,-1,0},{0,0,0}});
    check({{1,1,1e-180},{1,1,1e-175},{1,1,1e-200}});
    check({{0,1,1e-200},{1,2,1e200},{1,2,1}});
    std::mt19937_64 rng(7316);
    std::uniform_real_distribution<double> u(0,1);
    std::vector<Pair> v;
    for(int j=0;j<10000;++j){
        v.clear();int n=rng()%30;
        for(int k=0;k<n;++k){
            double a=j%2 ? u(rng)-.5 : int(rng()%11)-5;
            double b=a+(j%2 ? u(rng) : rng()%7);
            double w=(j%3 ? u(rng) : rng()%6);
            v.push_back({a,b,w});
        }
        check(v);
    }
    v.clear();
    for(int i=0;i<10000;++i){double a=u(rng);v.push_back({a,a+u(rng),u(rng)});}
    auto t=std::chrono::steady_clock::now();double z=0;
    for(int i=0;i<25;++i)z+=solve(v).score;
    double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count()/25;
    std::cout<<"10000 randomized checks passed. 10000 pairs, ms/call "<<ms<<", peak "<<z/25<<'\n';
}
