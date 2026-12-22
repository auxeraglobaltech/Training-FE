// ==========================================================================
//  ex31/rtl/ex31_top.sv
//  CDC training example 31 - Status synchronizer inside a retention domain
// ==========================================================================
module ex31_top (
  input  logic clk_a,
  input  logic rst_a_n,
  input  logic clk_b,
  input  logic por_b_n,
  input  logic set_stat,
  input  logic clr_stat,
  output logic stat_seen
);
  // ---------------- domain A ----------------
  logic stat_a;
  always_ff @(posedge clk_a or negedge rst_a_n) begin
    if (!rst_a_n)      stat_a <= 1'b0;
    else if (set_stat) stat_a <= 1'b1;
    else if (clr_stat) stat_a <= 1'b0;
  end

  // ---------------- domain B reset (local single-flop synchronizer) -------
  logic rst_b_q, rst_b_n;
  always_ff @(posedge clk_b or negedge por_b_n) begin
    if (!por_b_n) rst_b_q <= 1'b0;
    else          rst_b_q <= 1'b1;
  end
  assign rst_b_n = rst_b_q;

  // ---------------- domain B ----------------
  logic stat_b;
  stat_bridge u_br (
    .clk_dst(clk_b), .rst_dst_n(rst_b_n), .rst_src_n(rst_a_n),
    .stat_async(stat_a), .stat_sync(stat_b)
  );

  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) stat_seen <= 1'b0;
    else          stat_seen <= stat_b;
  end
endmodule
