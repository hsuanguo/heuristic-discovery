#ifndef TWO_TONE_OVERLAP_HPP
#define TWO_TONE_OVERLAP_HPP
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <vector>

namespace cover {
struct Pair { double lo,hi,w; };
struct Answer { double score,lo,hi; };

namespace detail {
using Count=std::uint64_t;
// 2*base nodes. max[v] = own[v] + max(max[2*v],max[2*v+1]).
// Each interval is inserted and erased on the identical disjoint cover.
// Unsigned wraparound implements subtraction without floating cancellation.
struct Tree {
    int base=1;
    std::vector<Count> maxv,own;
    explicit Tree(int n) {
        while(base<n) base*=2;
        maxv.assign(base*2,0); own.assign(base*2,0);
    }
    void add(int l,int r,Count w) {
        // Half-open index interval [l,r).
        l+=base; r+=base;
        int a=l,b=r-1;
        while(l<r){
            if(l&1){maxv[l]+=w; own[l]+=w; ++l;}
            if(r&1){--r; maxv[r]+=w; own[r]+=w;}
            l>>=1; r>>=1;
        }
        while(a!=b){
            a>>=1; b>>=1;
            maxv[a]=own[a]+std::max(maxv[2*a],maxv[2*a+1]);
            maxv[b]=own[b]+std::max(maxv[2*b],maxv[2*b+1]);
        }
        while((a>>=1))maxv[a]=own[a]+std::max(maxv[2*a],maxv[2*a+1]);
    }
    int argmax() const {
        int i=1;
        while(i<base) i=i*2+(maxv[2*i+1]>maxv[2*i]);
        return i-base;
    }
};
struct Rect { double center,left,top; Count weight; int lower,upper; };
struct Event { double left; int index; };
}

// Closed rectangles [lo-s,center] x [center,hi+s], s=(hi-lo)/2.
// Nonnegative weights imply that some maximizer is at a left x endpoint and
// a lower y endpoint (a center). Order ties prefer smaller x and then y.
// Coordinates use extended intermediates and round to double. For the supplied
// binary64 weights, upward fixed-point rounding costs less than 2^-60 of
// total mass per positive term, plus one final double rounding step.
// O(K log K) time, O(K) space. Input must have finite representable endpoints
// and a finite total; all zero or empty input returns {0,0,0}.
inline Answer solve(const std::vector<Pair>& candidates) {
    using namespace detail;
    if(candidates.size()>(1u<<28)) throw std::length_error("Too many rectangles");
    long double total=0;
    for(const auto&p:candidates){
        if(!(p.w>=0 && p.lo<=p.hi) || !std::isfinite(p.w) ||
           !std::isfinite(p.lo) || !std::isfinite(p.hi))
            throw std::invalid_argument("Invalid frequency pair or weight");
        total+=p.w;
    }
    if(total==0)return {0,0,0};
    int exponent=0;
    std::frexp(total,&exponent);
    const int shift=62-exponent;
    const long double factor=std::ldexp(1.L,shift);
    std::vector<Rect> R; R.reserve(candidates.size());
    for(const auto&p:candidates) if(p.w>0){
        long double a=p.lo,b=p.hi;
        Count q=static_cast<Count>(std::ceil((long double)p.w*factor));
        R.push_back({double((a+b)*.5L),double((3*a-b)*.5L),double((3*b-a)*.5L),
                     q,0,0});
    }
    std::sort(R.begin(),R.end(),[](const Rect& a,const Rect& b){return a.center<b.center;});
    const int n=int(R.size());
    std::vector<double> y; y.reserve(n);
    std::vector<Event> events; events.reserve(n);
    for(int i=0;i<n;++i){
        Rect& r=R[i];
        if(y.empty()||r.center!=y.back())y.push_back(r.center);
        r.lower=int(y.size())-1;
        events.push_back({r.left,i});
    }
    for(auto&r:R)r.upper=int(std::upper_bound(y.begin()+r.lower,y.end(),r.top)-y.begin());
    std::sort(events.begin(),events.end(),[](const Event& a,const Event& b){return a.left<b.left;});
    Tree tree(int(y.size()));
    Count peak=0; double xx=0,yy=0;
    int expired=0;
    for(int j=0;j<n;){
        double x=events[j].left;
        while(expired<n && R[expired].center<x){
            const auto&r=R[expired++];
            tree.add(r.lower,r.upper,Count(0)-r.weight);
        }
        do{
            const auto&r=R[events[j++].index];
            tree.add(r.lower,r.upper,r.weight);
        }while(j<n && events[j].left==x);
        if(tree.maxv[1]>peak){
            peak=tree.maxv[1]; xx=x; yy=y[tree.argmax()];
        }
    }
    long double exact=std::ldexp((long double)peak,-shift);
    double score=double(exact);
    if((long double)score<exact)
        score=std::nextafter(score,std::numeric_limits<double>::infinity());
    return {score,xx,yy};
}
} // namespace cover
#endif
