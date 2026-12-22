// ==========================================================================
//  ex34/rtl/ex34_top.sv
//  CDC training example 34 - Clock gating for an idle-able engine
// ==========================================================================
module ex34_top (
  input  logic       clk,
  input  logic       rst_n,
  input  logic       clk_pmu,
  input  logic       rst_pmu_n,
  input  logic       test_en,
  input  logic       eng_busy,
  input  logic       pmu_allow,
  output logic [7:0] eng_cnt,
  output logic [7:0] dsp_cnt
);
  // ---------------- engine: gated when not busy ----------------
  logic cg_en;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) cg_en <= 1'b1;
    else        cg_en <= eng_busy;
  end

  wire gclk_eng = clk & cg_en;

  always_ff @(posedge gclk_eng or negedge rst_n) begin
    if (!rst_n) eng_cnt <= '0;
    else        eng_cnt <= eng_cnt + 8'd1;
  end

  // ---------------- DSP: gated by the power manager ----------------
  logic pmu_en;
  always_ff @(posedge clk_pmu or negedge rst_pmu_n) begin
    if (!rst_pmu_n) pmu_en <= 1'b0;
    else            pmu_en <= pmu_allow;
  end

  logic gclk_dsp;
  icg_latch u_icg (.clk(clk), .en(pmu_en), .test_en(test_en), .gclk(gclk_dsp));

  always_ff @(posedge gclk_dsp or negedge rst_n) begin
    if (!rst_n) dsp_cnt <= '0;
    else        dsp_cnt <= dsp_cnt + 8'd1;
  end
endmodule
