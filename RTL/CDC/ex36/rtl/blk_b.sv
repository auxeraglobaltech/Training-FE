// ==========================================================================
//  ex36/rtl/blk_b.sv
//  CDC training example 36 - Three-domain job pipeline
// ==========================================================================
module blk_b (
  input  logic clk_b,
  input  logic rst_b_n,
  input  logic job_req_async,     // from blk_a
  input  logic b_ready_set,
  input  logic b_ready_clr,
  input  logic b_fault,
  output logic start_c,           // to blk_c
  output logic stat_sync          // to blk_c
);
  logic job_req_b, b_ready, b_err;

  cdc_sync_2ff u_sync_req (
    .clk_dst(clk_b), .rst_dst_n(rst_b_n), .d_async(job_req_async), .q_sync(job_req_b)
  );

  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) begin
      b_ready <= 1'b0;
      b_err   <= 1'b0;
    end else begin
      if (b_ready_set)      b_ready <= 1'b1;
      else if (b_ready_clr) b_ready <= 1'b0;
      if (b_fault)          b_err   <= 1'b1;
    end
  end

  assign start_c   = job_req_b & b_ready;
  assign stat_sync = b_err;
endmodule
