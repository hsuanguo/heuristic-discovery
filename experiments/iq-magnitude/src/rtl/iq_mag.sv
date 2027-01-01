// IQ magnitude with an unsigned output in units of 1/128 input LSB.
// W-bit two's-complement input, W+7-bit output. Preserve all fractional bits.
// BOOK=1 uses Chiueh & Tsai, eq. (9.40). BOOK=0 uses a certified minimax set.
// STYLE=0: direct max. STYLE=1: sum of positive increments.
// STYLE=2: shared shift/add network and max.
// No clock or input registers. Fixed shifts only. W >= 2.
module iq_mag #(
    parameter integer W = 12,
    parameter integer BOOK = 0,
    parameter integer STYLE = 2
)(
    input  wire signed [W-1:0] i_in,
    input  wire signed [W-1:0] q_in,
    output wire        [W+6:0] mag_q7
);
    localparam integer N = W + 7;
    // The most negative input has representable unsigned magnitude 2^(W-1).
    wire [W-1:0] ai = i_in[W-1] ? -$unsigned(i_in) : $unsigned(i_in);
    wire [W-1:0] aq = q_in[W-1] ? -$unsigned(q_in) : $unsigned(q_in);
    wire [N-1:0] x = {7'b0, (ai >= aq ? ai : aq)};
    wire [N-1:0] y = {7'b0, (ai >= aq ? aq : ai)};
    if (STYLE != 1) begin : g_max
        wire [N-1:0] a, b, c, d;
        if (STYLE == 2 && BOOK != 0) begin : g_ref_shared
            // N-bit modular intermediate values. All final candidates fit.
            wire [N-1:0] r = (y<<1) + y;
            wire [N-1:0] s = (x<<3) + r;
            wire [N-1:0] t = x - (y<<2);
            wire [N-1:0] u = t + (x<<1);
            wire [N-1:0] v = b + (y<<3);
            assign b = (s<<4) - s;
            assign a = b + (t<<3);
            assign c = v - (u<<2);
            assign d = v - (u<<3);
        end else if (STYLE == 2) begin : g_opt_shared
            wire [N-1:0] r = (x<<4) + y;
            wire [N-1:0] s = (x<<2) + y;
            wire [N-1:0] t = (x<<2) - y;
            wire [N-1:0] u = x + y;
            wire [N-1:0] v = r + (u<<1);
            wire [N-1:0] z = v + (u<<6);
            assign a = r<<3;
            assign b = (s<<5) - t;
            assign c = z + (t<<3);
            assign d = z + (u<<4);
        end else if (BOOK != 0) begin : g_ref
            assign a = (x<<7) + (y<<4) - (y<<2) + y;
            assign b = (x<<7) - (x<<3) + (y<<6) - (y<<4) - (y<<2) + y;
            assign c = (x<<7) - (x<<4) - (x<<2) + (y<<6) + (y<<2) + y;
            assign d = (x<<6) + (x<<5) + (y<<6) + (y<<4) + (y<<2) + y;
        end else begin : g_opt
            assign a = (x<<7) + (y<<3);
            assign b = (x<<7) - (x<<2) + (y<<5) + y;
            assign c = (x<<7) - (x<<4) + (x<<1) + (y<<6) - (y<<2) - y;
            assign d = (x<<6) + (x<<5) + (x<<1) + (y<<6) + (y<<4) + (y<<2) - y;
        end
        wire [N-1:0] ab = a >= b ? a : b;
        wire [N-1:0] cd = c >= d ? c : d;
        assign mag_q7 = ab >= cd ? ab : cd;
    end else begin : g_hinge
        // Consecutive slopes intersect in increasing order. The upper
        // envelope equals the first line plus the positive differences.
        // N bits suffice for the sign of each difference BEFORE rescaling.
        wire [N-1:0] t, u, v, h0, h1, h2, h3;
        wire [N-1:0] pt = t[N-1] ? {N{1'b0}} : t;
        wire [N-1:0] pu = u[N-1] ? {N{1'b0}} : u;
        wire [N-1:0] pv = v[N-1] ? {N{1'b0}} : v;
        if (BOOK != 0) begin : g_ref
            assign t = (y<<2) - x;
            assign u = (y<<1) - x;
            assign v = (u<<1) - x;
            assign h0 = (x<<7) + (y<<4) - (y<<2) + y;
            assign h1 = pt<<3;
            assign h2 = (pu<<3) + (pu<<2);
            assign h3 = pv<<2;
        end else begin : g_opt
            assign t = (y<<5) - (y<<3) + y - (x<<2);
            assign u = (y<<4) - (y<<2) + y - (x<<2) - x;
            assign v = (y<<1) + y - (x<<1);
            assign h0 = (x<<7) + (y<<3);
            assign h1 = pt;
            assign h2 = pu<<1;
            assign h3 = pv<<3;
        end
        assign mag_q7 = h0 + h1 + h2 + h3;
    end
endmodule
