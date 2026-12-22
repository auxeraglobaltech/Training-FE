// ==========================================================================
//  ex21/rtl/ex21_top.sv
//  CDC training example 21 - Threshold register using MUX-recirculation sync
// ==========================================================================
module ex21_top (
  input  logic        clk_a,
  input  logic        rst_a_n,
  input  logic        clk_b,
  input  logic        rst_b_n,
  input  logic        thr_wr,
  input  logic [11:0] thr_wdata,
  input  logic [11:0] level_b,
  output logic        busy_a,
  output logic        over_thr
);
  // ---------------- source (clk_a) ----------------
  logic [11:0] thr_hold;
  logic        req_tgl, ack_tgl_s, ack_tgl_a;

  always_ff @(posedge clk_a or negedge rst_a_n) begin
    if (!rst_a_n) begin
      thr_hold <= 12'hFFF;
      req_tgl  <= 1'b0;
    end else if (thr_wr && !busy_a) begin
      thr_hold <= thr_wdata;
      req_tgl  <= ~req_tgl;
    end
  end

  logic ack_tgl;   // from clk_b
  cdc_sync_2ff u_sync_ack (
    .clk_dst(clk_a), .rst_dst_n(rst_a_n), .d_async(ack_tgl), .q_sync(ack_tgl_a)
  );
  assign busy_a = req_tgl ^ ack_tgl_a;

  // ---------------- destination (clk_b) ----------------
  logic        req_tgl_b;
  logic [11:0] thr_b;

  cdc_sync_2ff u_sync_req (
    .clk_dst(clk_b), .rst_dst_n(rst_b_n), .d_async(req_tgl), .q_sync(req_tgl_b)
  );

  wire load_b = req_tgl_b ^ ack_tgl;

  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) begin
      thr_b   <= 12'hFFF;
      ack_tgl <= 1'b0;
      over_thr <= 1'b0;
    end else begin
      thr_b    <= load_b ? thr_hold : thr_b;     // MUX recirculation
      if (load_b) ack_tgl <= req_tgl_b;
      over_thr <= (level_b > thr_b);
    end
  end
endmodule
