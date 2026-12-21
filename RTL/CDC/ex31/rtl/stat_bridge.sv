// ==========================================================================
//  ex31/rtl/stat_bridge.sv
//  CDC training example 31 - Status synchronizer inside a retention domain
// ==========================================================================
module stat_bridge (
  input  logic clk_dst,
  input  logic rst_dst_n,
  input  logic rst_src_n,
  input  logic stat_async,
  output logic stat_sync
);
  // Synchronizer is reset with the source so a stale status is cleared
  // as soon as the source side is reset.
  cdc_sync_2ff u_sync (
    .clk_dst  (clk_dst),
    .rst_dst_n(rst_src_n),
    .d_async  (stat_async),
    .q_sync   (stat_sync)
  );
endmodule
