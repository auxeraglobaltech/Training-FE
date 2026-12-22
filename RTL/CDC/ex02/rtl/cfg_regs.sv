// ==========================================================================
//  ex02/rtl/cfg_regs.sv
//  CDC training example 02 - Runtime gain register for a DSP datapath
// ==========================================================================
module cfg_regs (
  input  logic       clk_cfg,
  input  logic       rst_cfg_n,
  input  logic       wr_en,
  input  logic [1:0] wr_addr,
  input  logic [7:0] wr_data,
  output logic [7:0] gain,
  output logic [7:0] offset
);
  always_ff @(posedge clk_cfg or negedge rst_cfg_n) begin
    if (!rst_cfg_n) begin
      gain   <= 8'h10;
      offset <= 8'h00;
    end else if (wr_en) begin
      case (wr_addr)
        2'd0: gain   <= wr_data;
        2'd1: offset <= wr_data;
        default: ;
      endcase
    end
  end
endmodule
