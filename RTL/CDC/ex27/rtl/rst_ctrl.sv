// ==========================================================================
//  ex27/rtl/rst_ctrl.sv
//  CDC training example 27 - Power-on reset distribution for two domains
// ==========================================================================
module rst_ctrl (
  input  logic clk_a,
  input  logic clk_b,
  input  logic por_n,
  output logic rst_a_n,
  output logic rst_b_n
);
  cdc_reset_sync u_rs_a (.clk(clk_a), .rst_async_n(por_n), .rst_sync_n(rst_a_n));
  cdc_reset_sync u_rs_b (.clk(clk_b), .rst_async_n(por_n), .rst_sync_n(rst_b_n));
endmodule
