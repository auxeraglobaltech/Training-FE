// ==========================================================================
//  ex17/rtl/egress_port.sv
//  CDC training example 17 - Credit return from a fast egress port
// ==========================================================================
module egress_port (
  input  logic clk_eg,
  input  logic rst_eg_n,
  input  logic flit_sent,      // may be asserted every cycle during a burst
  output logic credit_ret
);
  always_ff @(posedge clk_eg or negedge rst_eg_n) begin
    if (!rst_eg_n) credit_ret <= 1'b0;
    else           credit_ret <= flit_sent;
  end
endmodule
