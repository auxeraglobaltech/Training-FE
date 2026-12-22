// ==========================================================================
//  ex19/rtl/rate_src.sv
//  CDC training example 19 - Sample-rate update handshake
// ==========================================================================
module rate_src (
  input  logic        clk_s,
  input  logic        rst_s_n,
  input  logic        wr,
  input  logic [15:0] wr_data,
  input  logic        ack_async,
  output logic        req,
  output logic [15:0] data
);
  logic ack_s;

  cdc_sync_2ff u_sync_ack (
    .clk_dst(clk_s), .rst_dst_n(rst_s_n), .d_async(ack_async), .q_sync(ack_s)
  );

  // Holding register always reflects the latest software value.
  always_ff @(posedge clk_s or negedge rst_s_n) begin
    if (!rst_s_n)  data <= 16'd48000;
    else if (wr)   data <= wr_data;
  end

  always_ff @(posedge clk_s or negedge rst_s_n) begin
    if (!rst_s_n)              req <= 1'b0;
    else if (wr)               req <= 1'b1;
    else if (ack_s)            req <= 1'b0;
  end
endmodule
