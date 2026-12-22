// ==========================================================================
//  ex07/rtl/err_collect.sv
//  CDC training example 07 - Error flag sent to a safety monitor
// ==========================================================================
module err_collect (
  input  logic clk_src,
  input  logic rst_src_n,
  input  logic ecc_err,
  input  logic parity_err,
  output logic ecc_flag,
  output logic parity_flag
);
  always_ff @(posedge clk_src or negedge rst_src_n) begin
    if (!rst_src_n) begin
      ecc_flag    <= 1'b0;
      parity_flag <= 1'b0;
    end else begin
      if (ecc_err)    ecc_flag    <= 1'b1;
      if (parity_err) parity_flag <= 1'b1;
    end
  end
endmodule
