// ==========================================================================
//  ex20/rtl/coef_rx.sv
//  CDC training example 20 - Coefficient update using a synchronized load strobe
// ==========================================================================
module coef_rx (
  input  logic        clk_b,
  input  logic        rst_b_n,
  input  logic        load_tgl_async,
  input  logic [23:0] coef_async,
  output logic [23:0] coef
);
  logic tgl_s, tgl_s_d;

  cdc_sync_2ff u_sync (
    .clk_dst(clk_b), .rst_dst_n(rst_b_n), .d_async(load_tgl_async), .q_sync(tgl_s)
  );

  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) begin
      tgl_s_d <= 1'b0;
      coef    <= '0;
    end else begin
      tgl_s_d <= tgl_s;
      if (tgl_s ^ tgl_s_d) coef <= coef_async;
    end
  end
endmodule
