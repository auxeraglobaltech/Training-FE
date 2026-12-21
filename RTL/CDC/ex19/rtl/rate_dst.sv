// ==========================================================================
//  ex19/rtl/rate_dst.sv
//  CDC training example 19 - Sample-rate update handshake
// ==========================================================================
module rate_dst (
  input  logic        clk_d,
  input  logic        rst_d_n,
  input  logic        req_async,
  input  logic [15:0] data_async,
  output logic        ack,
  output logic [15:0] rate
);
  logic req_s, req_s_d;

  cdc_sync_2ff u_sync_req (
    .clk_dst(clk_d), .rst_dst_n(rst_d_n), .d_async(req_async), .q_sync(req_s)
  );

  always_ff @(posedge clk_d or negedge rst_d_n) begin
    if (!rst_d_n) begin
      req_s_d <= 1'b0;
      rate    <= 16'd48000;
      ack     <= 1'b0;
    end else begin
      req_s_d <= req_s;
      if (req_s & ~req_s_d) rate <= data_async;
      ack <= req_s;
    end
  end
endmodule
