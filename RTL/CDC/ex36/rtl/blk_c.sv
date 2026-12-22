// ==========================================================================
//  ex36/rtl/blk_c.sv
//  CDC training example 36 - Three-domain job pipeline
// ==========================================================================
module blk_c (
  input  logic       clk_c,
  input  logic       rst_c_n,
  input  logic       start_in,
  input  logic       stat_sync,
  output logic [7:0] run_cnt,
  output logic       halted
);
  logic start_c;

  cdc_sync_2ff u_sync_start (
    .clk_dst(clk_c), .rst_dst_n(rst_c_n), .d_async(start_in), .q_sync(start_c)
  );

  always_ff @(posedge clk_c or negedge rst_c_n) begin
    if (!rst_c_n) begin
      run_cnt <= '0;
      halted  <= 1'b0;
    end else begin
      halted <= stat_sync;
      if (start_c && !stat_sync) run_cnt <= run_cnt + 8'd1;
    end
  end
endmodule
