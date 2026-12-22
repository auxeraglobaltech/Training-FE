// ==========================================================================
//  ex36/rtl/ex36_top.sv
//  CDC training example 36 - Three-domain job pipeline
// ==========================================================================
module ex36_top (
  input  logic       clk_a,
  input  logic       rst_a_n,
  input  logic       clk_b,
  input  logic       rst_b_n,
  input  logic       clk_c,
  input  logic       rst_c_n,
  input  logic       submit,
  input  logic       retire,
  input  logic       b_ready_set,
  input  logic       b_ready_clr,
  input  logic       b_fault,
  output logic [7:0] run_cnt,
  output logic       halted
);
  logic job_req, start_c, stat_b;

  blk_a u_a (.clk_a, .rst_a_n, .submit, .retire, .job_req);

  blk_b u_b (
    .clk_b, .rst_b_n, .job_req_async(job_req),
    .b_ready_set, .b_ready_clr, .b_fault,
    .start_c, .stat_sync(stat_b)
  );

  blk_c u_c (
    .clk_c, .rst_c_n, .start_in(start_c), .stat_sync(stat_b), .run_cnt, .halted
  );
endmodule
