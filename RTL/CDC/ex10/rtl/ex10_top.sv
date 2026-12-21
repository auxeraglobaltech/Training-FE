// ==========================================================================
//  ex10/rtl/ex10_top.sv
//  CDC training example 10 - Event counter read by a performance monitor
// ==========================================================================
module ex10_top (
  input  logic       clk_ev,
  input  logic       rst_ev_n,
  input  logic       clk_mon,
  input  logic       rst_mon_n,
  input  logic       ev,
  output logic [7:0] delta,
  output logic [7:0] snapshot
);
  logic [7:0] count, count_mon, count_prev;

  ev_counter u_cnt (.clk_ev, .rst_ev_n, .ev, .count);

  cdc_sync_2ff #(.WIDTH(8)) u_sync_cnt (
    .clk_dst  (clk_mon),
    .rst_dst_n(rst_mon_n),
    .d_async  (count),
    .q_sync   (count_mon)
  );

  always_ff @(posedge clk_mon or negedge rst_mon_n) begin
    if (!rst_mon_n) begin
      count_prev <= '0;
      delta      <= '0;
      snapshot   <= '0;
    end else begin
      count_prev <= count_mon;
      delta      <= count_mon - count_prev;
      snapshot   <= count_mon;
    end
  end
endmodule
