// ==========================================================================
//  ex19/rtl/ex19_top.sv
//  CDC training example 19 - Sample-rate update handshake
// ==========================================================================
module ex19_top (
  input  logic        clk_s,
  input  logic        rst_s_n,
  input  logic        clk_d,
  input  logic        rst_d_n,
  input  logic        wr,
  input  logic [15:0] wr_data,
  output logic [15:0] rate
);
  logic        req, ack;
  logic [15:0] data;

  rate_src u_src (.clk_s, .rst_s_n, .wr, .wr_data, .ack_async(ack), .req, .data);
  rate_dst u_dst (.clk_d, .rst_d_n, .req_async(req), .data_async(data), .ack, .rate);
endmodule
