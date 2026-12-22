// ==========================================================================
//  ex20/rtl/coef_tx.sv
//  CDC training example 20 - Coefficient update using a synchronized load strobe
// ==========================================================================
module coef_tx (
  input  logic        clk_a,
  input  logic        rst_a_n,
  input  logic        coef_wr,
  input  logic [23:0] coef_wdata,
  output logic [23:0] coef_hold,
  output logic        load_tgl
);
  always_ff @(posedge clk_a or negedge rst_a_n) begin
    if (!rst_a_n) begin
      coef_hold <= '0;
      load_tgl  <= 1'b0;
    end else if (coef_wr) begin
      coef_hold <= coef_wdata;
      load_tgl  <= ~load_tgl;
    end
  end
endmodule
