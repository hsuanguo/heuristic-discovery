// Two-tone continuous ordinary least squares, with complex amplitudes projected out.
// Frequency units inside the optimizer are DFT bins. The two reported frequencies
// are cycles/sample. No signal, amplitude, spacing or noise prior is used.
#include <algorithm>
#include <cmath>
#include <complex>
#include <limits>
#include <vector>
using Z = std::complex<double>;
constexpr double pi = 3.14159265358979323846;
constexpr double floor_u = 1e-8;  // numerical separation floor: 0.0002 bin

struct Point { double c, u; }; // center and squared half-gap
struct Fit {
    double rss = 0, cc = 0, cu = 0, uu = 0, gc = 0, gu = 0;
};
struct Row { double t, p, q; Z y; };

// The even and odd columns are orthogonal on the centered time grid.
Fit evaluate(const Z* x, std::vector<Row>& rows, Point f) {
    const int n = rows.size();
    const double dt = 2*pi/n, t0 = -(n-1)*dt/2, h = std::sqrt(f.u);
    Z carrier = std::polar(1., -f.c*t0), dc = std::polar(1., -f.c*dt);
    Z phase = std::polar(1., h*t0), dh = std::polar(1., h*dt);
    double pp = 0, qq = 0;
    Z A = 0, B = 0;
    for (int j = 0; j < n; ++j, carrier *= dc, phase *= dh) {
        double p = phase.real(), q = phase.imag()/h;
        rows[j] = {t0+dt*j, p, q, x[j]*carrier};
        pp += p*p; qq += q*q;
        A += p*rows[j].y; B += q*rows[j].y;
    }
    A /= pp; B /= qq;
    Fit fit;
    Z pc = 0, qc = 0, pu = 0, qu = 0;
    for (const auto& [t,p,q,y] : rows) {
        Z m = p*A + q*B, r = y-m;
        Z c = Z(0,t)*m, u = -0.5*t*q*A + 0.5*(t*p-q)/f.u*B;
        fit.rss += std::norm(r);
        fit.gc += std::real(std::conj(c)*r);
        fit.gu += std::real(std::conj(u)*r);
        fit.cc += std::norm(c);
        fit.cu += std::real(std::conj(c)*u);
        fit.uu += std::norm(u);
        pc += p*c; qc += q*c; pu += p*u; qu += q*u;
    }
    // Project the two derivatives off the fitted columns (reduced Gauss-Newton).
    fit.cc -= std::norm(pc)/pp + std::norm(qc)/qq;
    fit.cu -= std::real(std::conj(pc)*pu)/pp + std::real(std::conj(qc)*qu)/qq;
    fit.uu -= std::norm(pu)/pp + std::norm(qu)/qq;
    return fit;
}

extern "C" void nls(int batch, int n, int starts, const Z* y, const double* init, double* out) {
    std::vector<Row> rows(n);
    for (int i=0; i<batch; ++i, y+=n, out+=4) {
        double best = std::numeric_limits<double>::infinity();
        for (int s=0; s<starts; ++s, init+=2) {
            double h = std::abs(init[1]-init[0])*n/2;
            Point v{(init[0]+init[1])*n/2, std::max(h*h, floor_u)};
            Fit f = evaluate(y,rows,v);
            double lambda = 1e-6;
            int iter = 0;
            for (; iter<3000; ++iter) {
                double a = f.cc*(1+lambda), b = f.cu, d = f.uu*(1+lambda);
                double det = a*d-b*b;
                if (!(det>0)) break;
                double du = std::max((a*f.gu-b*f.gc)/det, floor_u-v.u);
                double dc = (f.gc - b*du)/a;
                if (std::abs(dc)+std::abs(du)<1e-11) break;
                Point trial{v.c+dc, std::max(floor_u, v.u+du)};
                if (std::abs(trial.c)+std::sqrt(trial.u)<n/2.) {
                    Fit g = evaluate(y,rows,trial);
                    if (g.rss < f.rss) {
                        bool done = f.rss-g.rss < 1e-12*f.rss;
                        v = trial; f = g;
                        if (done) break;
                        lambda = std::max(1e-12, lambda*.25);
                        continue;
                    }
                }
                lambda *= 8;
            }
            if (f.rss < best) {
                best = f.rss; h = std::sqrt(v.u);
                out[0] = (v.c-h)/n; out[1] = (v.c+h)/n;
                out[2] = best; out[3] = iter;
            }
        }
    }
}
