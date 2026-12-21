// ==========================================================================
//  ex05/rtl/ex05_top.sv
//  CDC training example 05 - Idle indication for a power controller
// ==========================================================================
module ex05_top (
  input  logic clk_eng,
  input  logic rst_eng_n,
  input  logic clk_pmu,
  input  logic rst_pmu_n,
  input  logic push,
  input  logic pop,
  input  logic job_start,
  input  logic job_end,
  output logic pwr_down_ok
);
  logic fifo_empty, eng_idle;
  logic quiet_pmu;

  xfer_engine u_eng (
    .clk_eng, .rst_eng_n, .push, .pop, .job_start, .job_end,
    .fifo_empty, .eng_idle
  );

  // Engine is quiet when nothing is queued and no job is active.
  wire quiet = fifo_empty & eng_idle;

  cdc_sync_2ff u_sync (
    .clk_dst  (clk_pmu),
    .rst_dst_n(rst_pmu_n),
    .d_async  (quiet),
    .q_sync   (quiet_pmu)
  );

  always_ff @(posedge clk_pmu or negedge rst_pmu_n) begin
    if (!rst_pmu_n) pwr_down_ok <= 1'b0;
    else            pwr_down_ok <= quiet_pmu;
  end
endmodule
