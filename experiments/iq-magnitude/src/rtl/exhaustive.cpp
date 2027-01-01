// Twelve-bit IQ domain. Test each circuit against the defining integer equations.
#include "Vboth.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
struct Stats {
    double peak = 0, sum2 = 0, mean = 0;
    int wi = 0, wq = 0;
    uint64_t n = 0;
    void update(int i, int q, int z, double r128) {
        if (r128==0) return;
        double e = z / r128 - 1;
        if (std::abs(e)>peak) { peak=std::abs(e); wi=i; wq=q; }
        sum2+=e*e; mean+=e; ++n;
    }
    void print(const char* name) const {
        std::printf("%s  worst=%.10f%%  at (%d,%d)  rms=%.10f%%  signed_mean=%.10f%%  nonzero=%llu\n",
            name, peak*100, wi,wq, std::sqrt(sum2/n)*100, mean/n*100,(unsigned long long)n);
    }
};
int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    Vboth dut;
    Stats book,opt;
    for (int i=-2048; i<2048; ++i) for(int q=-2048; q<2048; ++q) {
        dut.i_in=i&4095; dut.q_in=q&4095; dut.eval();
        int x=std::max(std::abs(i),std::abs(q)), y=std::min(std::abs(i),std::abs(q));
        // Book equations (9.39)-(9.40), implemented with the original boundaries.
        int a=(4*y<=x)?128*x+13*y:(2*y<=x)?120*x+45*y:(4*y<=3*x)?108*x+69*y:96*x+85*y;
        int b=std::max({128*x+8*y,124*x+33*y,114*x+59*y,98*x+83*y});
        if (a!=int(dut.ref_m)||a!=int(dut.ref_h)||a!=int(dut.ref_s)||
            b!=int(dut.opt_m)||b!=int(dut.opt_h)||b!=int(dut.opt_s)) {
            std::fprintf(stderr,"Mismatch at I=%d Q=%d\n", i,q); return 1;
        }
        double r128=128*std::sqrt(double(i*i+q*q));
        book.update(i,q,a,r128); opt.update(i,q,b,r128);
    }
    dut.final();
    std::puts("PASS   16777216 IQ pairs x 6 RTL implementations, including (0,0)");
    book.print("book"); opt.print("opt ");
}
