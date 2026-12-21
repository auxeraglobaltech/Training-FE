// ==========================================================================
//  ex36/rtl/blk_a.sv
//  CDC training example 36 - Three-domain job pipeline
// ==========================================================================
module blk_a (
  input  logic clk_a,
  input  logic rst_a_n,
  input  logic submit,
  input  logic retire,
  output logic job_req
);
  always_ff @(posedge clk_a or negedge rst_a_n) begin
    if (!rst_a_n)    job_req <= 1'b0;
    else if (submit) job_req <= 1'b1;
    else if (retire) job_req <= 1'b0;
  end
endmodule
