// ==========================================================================
//  ex17/rtl/ex17_top.sv
//  CDC training example 17 - Credit return from a fast egress port
// ==========================================================================
module ex17_top (
  input  logic       clk_eg,
  input  logic       rst_eg_n,
  input  logic       clk_core,
  input  logic       rst_core_n,
  input  logic       flit_sent,
  input  logic       flit_issue,
  output logic [4:0] credits,
  output logic       credit_underflow
);
  logic credit_ret, credit_ret_core;

  egress_port u_eg (.clk_eg, .rst_eg_n, .flit_sent, .credit_ret);

  cdc_pulse_sync u_ps (
    .clk_src  (clk_eg),
    .rst_src_n(rst_eg_n),
    .pulse_src(credit_ret),
    .clk_dst  (clk_core),
    .rst_dst_n(rst_core_n),
    .pulse_dst(credit_ret_core)
  );

  always_ff @(posedge clk_core or negedge rst_core_n) begin
    if (!rst_core_n) begin
      credits          <= 5'd16;
      credit_underflow <= 1'b0;
    end else begin
      case ({flit_issue, credit_ret_core})
        2'b10:   credits <= credits - 5'd1;
        2'b01:   credits <= credits + 5'd1;
        default: ;
      endcase
      if (flit_issue && credits == 0) credit_underflow <= 1'b1;
    end
  end
endmodule
