// ==========================================================================
//  ex18/rtl/ex18_top.sv
//  CDC training example 18 - Configuration word transfer with 4-phase handshake
// ==========================================================================
module ex18_top (
  input  logic        clk_s,
  input  logic        rst_s_n,
  input  logic        clk_d,
  input  logic        rst_d_n,
  input  logic        send,
  input  logic [31:0] send_data,
  output logic        ready,
  output logic        valid,
  output logic [31:0] q
);
  logic        req, ack;
  logic [31:0] data;

  hs_src u_src (.clk_s, .rst_s_n, .send, .send_data, .ack_async(ack),
                .req, .data, .ready);
  hs_dst u_dst (.clk_d, .rst_d_n, .req_async(req), .data_async(data),
                .ack, .valid, .q);
endmodule
