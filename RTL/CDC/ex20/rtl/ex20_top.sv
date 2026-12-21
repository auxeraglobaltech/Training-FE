// ==========================================================================
//  ex20/rtl/ex20_top.sv
//  CDC training example 20 - Coefficient update using a synchronized load strobe
// ==========================================================================
module ex20_top (
  input  logic        clk_a,
  input  logic        rst_a_n,
  input  logic        clk_b,
  input  logic        rst_b_n,
  input  logic        coef_wr,
  input  logic [23:0] coef_wdata,
  output logic [23:0] coef
);
  logic [23:0] coef_hold;
  logic        load_tgl;

  coef_tx u_tx (.clk_a, .rst_a_n, .coef_wr, .coef_wdata, .coef_hold, .load_tgl);
  coef_rx u_rx (.clk_b, .rst_b_n, .load_tgl_async(load_tgl), .coef_async(coef_hold), .coef);
endmodule
