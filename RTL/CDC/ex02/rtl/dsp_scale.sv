// ==========================================================================
//  ex02/rtl/dsp_scale.sv
//  CDC training example 02 - Runtime gain register for a DSP datapath
// ==========================================================================
module dsp_scale (
  input  logic        clk_dsp,
  input  logic        rst_dsp_n,
  input  logic        in_valid,
  input  logic [11:0] in_sample,
  input  logic [7:0]  gain,
  input  logic [7:0]  offset,
  output logic        out_valid,
  output logic [19:0] out_sample
);
  always_ff @(posedge clk_dsp or negedge rst_dsp_n) begin
    if (!rst_dsp_n) begin
      out_valid  <= 1'b0;
      out_sample <= '0;
    end else begin
      out_valid <= in_valid;
      if (in_valid) out_sample <= in_sample * gain + {12'd0, offset};
    end
  end
endmodule
