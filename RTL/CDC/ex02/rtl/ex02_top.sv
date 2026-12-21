// ==========================================================================
//  ex02/rtl/ex02_top.sv
//  CDC training example 02 - Runtime gain register for a DSP datapath
// ==========================================================================
module ex02_top (
  input  logic        clk_cfg,
  input  logic        rst_cfg_n,
  input  logic        clk_dsp,
  input  logic        rst_dsp_n,
  input  logic        wr_en,
  input  logic [1:0]  wr_addr,
  input  logic [7:0]  wr_data,
  input  logic        in_valid,
  input  logic [11:0] in_sample,
  output logic        out_valid,
  output logic [19:0] out_sample
);
  logic [7:0] gain, offset;

  cfg_regs u_cfg (
    .clk_cfg, .rst_cfg_n, .wr_en, .wr_addr, .wr_data, .gain, .offset
  );

  dsp_scale u_dsp (
    .clk_dsp, .rst_dsp_n, .in_valid, .in_sample, .gain, .offset,
    .out_valid, .out_sample
  );
endmodule
