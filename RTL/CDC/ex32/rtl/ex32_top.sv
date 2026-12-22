// ==========================================================================
//  ex32/rtl/ex32_top.sv
//  CDC training example 32 - Run-time clock source selection
// ==========================================================================
module ex32_top (
  input  logic       clk_cfg,
  input  logic       rst_cfg_n,
  input  logic       clk_a,
  input  logic       clk_b,
  input  logic       rst_core_n,
  input  logic       sel_wr,
  input  logic       sel_val,
  output logic [7:0] core_cnt
);
  // ---------------- clock select register ----------------
  logic clk_sel;
  always_ff @(posedge clk_cfg or negedge rst_cfg_n) begin
    if (!rst_cfg_n)  clk_sel <= 1'b0;
    else if (sel_wr) clk_sel <= sel_val;
  end

  // ---------------- core clock ----------------
  wire clk_core = clk_sel ? clk_b : clk_a;

  always_ff @(posedge clk_core or negedge rst_core_n) begin
    if (!rst_core_n) core_cnt <= '0;
    else             core_cnt <= core_cnt + 8'd1;
  end
endmodule
