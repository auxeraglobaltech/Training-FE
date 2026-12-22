// ==========================================================================
//  ex33/rtl/ex33_top.sv
//  CDC training example 33 - Glitch-free clock switch
// ==========================================================================
module ex33_top (
  input  logic       clk_cfg,
  input  logic       rst_cfg_n,
  input  logic       clk_a,
  input  logic       clk_b,
  input  logic       rst_sw_n,
  input  logic       rst_core_n,
  input  logic       sel_wr,
  input  logic       sel_val,
  output logic [7:0] core_cnt
);
  logic clk_sel;
  always_ff @(posedge clk_cfg or negedge rst_cfg_n) begin
    if (!rst_cfg_n)  clk_sel <= 1'b0;
    else if (sel_wr) clk_sel <= sel_val;
  end

  logic clk_core;
  clk_switch u_sw (
    .clk_a, .clk_b, .rst_n(rst_sw_n), .sel(clk_sel), .clk_out(clk_core)
  );

  always_ff @(posedge clk_core or negedge rst_core_n) begin
    if (!rst_core_n) core_cnt <= '0;
    else             core_cnt <= core_cnt + 8'd1;
  end
endmodule
