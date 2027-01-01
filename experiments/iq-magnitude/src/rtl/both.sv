// Simulation wrapper, default W=12
module both(input wire signed [11:0] i_in, q_in,
            output wire [18:0] opt_m, opt_h, ref_m, ref_h, opt_s, ref_s);
    iq_mag #(.BOOK(0),.STYLE(0)) cm(i_in,q_in,opt_m);
    iq_mag #(.BOOK(0),.STYLE(1)) ch(i_in,q_in,opt_h);
    iq_mag #(.BOOK(1),.STYLE(0)) rm(i_in,q_in,ref_m);
    iq_mag #(.BOOK(1),.STYLE(1)) rh(i_in,q_in,ref_h);
    iq_mag #(.BOOK(0),.STYLE(2)) cs(i_in,q_in,opt_s);
    iq_mag #(.BOOK(1),.STYLE(2)) rs(i_in,q_in,ref_s);
endmodule
