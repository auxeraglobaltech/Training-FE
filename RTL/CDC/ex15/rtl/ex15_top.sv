// ==========================================================================
//  ex15/rtl/ex15_top.sv
//  CDC training example 15 - Packet-drop event counter
// ==========================================================================
module ex15_top (
  input  logic        clk_net,
  input  logic        rst_net_n,
  input  logic        clk_stat,
  input  logic        rst_stat_n,
  input  logic        pkt_drop,      // 1-cycle strobe in clk_net
  output logic [15:0] drop_count
);
  // register the strobe so the crossing starts at a flop
  logic drop_q;
  always_ff @(posedge clk_net or negedge rst_net_n) begin
    if (!rst_net_n) drop_q <= 1'b0;
    else            drop_q <= pkt_drop;
  end

  logic drop_s, drop_s_d;
  cdc_sync_2ff u_sync (
    .clk_dst  (clk_stat),
    .rst_dst_n(rst_stat_n),
    .d_async  (drop_q),
    .q_sync   (drop_s)
  );

  always_ff @(posedge clk_stat or negedge rst_stat_n) begin
    if (!rst_stat_n) begin
      drop_s_d   <= 1'b0;
      drop_count <= '0;
    end else begin
      drop_s_d <= drop_s;
      if (drop_s & ~drop_s_d) drop_count <= drop_count + 16'd1;
    end
  end
endmodule
