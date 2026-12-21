// ==========================================================================
//  ex14/rtl/ex14_top.sv
//  CDC training example 14 - Timestamp transfer using a Gray-coded counter
// ==========================================================================
module ex14_top (
  input  logic       clk_ts,
  input  logic       rst_ts_n,
  input  logic       clk_log,
  input  logic       rst_log_n,
  input  logic       tick,
  output logic [5:0] ts_log
);
  logic [5:0] gray_ts, gray_log;

  gray_counter #(.W(6)) u_cnt (
    .clk(clk_ts), .rst_n(rst_ts_n), .inc(tick), .gray_q(gray_ts)
  );

  cdc_sync_2ff #(.WIDTH(6)) u_sync (
    .clk_dst  (clk_log),
    .rst_dst_n(rst_log_n),
    .d_async  (gray_ts),
    .q_sync   (gray_log)
  );

  always_ff @(posedge clk_log or negedge rst_log_n) begin
    if (!rst_log_n) ts_log <= '0;
    else for (int i = 0; i < 6; i++) ts_log[i] <= ^(gray_log >> i);
  end
endmodule
