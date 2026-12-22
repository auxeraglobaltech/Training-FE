// ==========================================================================
//  ex18/rtl/hs_dst.sv
//  CDC training example 18 - Configuration word transfer with 4-phase handshake
// ==========================================================================
module hs_dst (
  input  logic        clk_d,
  input  logic        rst_d_n,
  input  logic        req_async,
  input  logic [31:0] data_async,
  output logic        ack,
  output logic        valid,
  output logic [31:0] q
);
  logic req_s;

  cdc_sync_2ff u_sync_req (
    .clk_dst(clk_d), .rst_dst_n(rst_d_n), .d_async(req_async), .q_sync(req_s)
  );

  always_ff @(posedge clk_d or negedge rst_d_n) begin
    if (!rst_d_n) begin
      ack   <= 1'b0;
      valid <= 1'b0;
      q     <= '0;
    end else begin
      valid <= 1'b0;
      if (req_s && !ack) begin
        q     <= data_async;   // stable: source holds data while req/ack high
        valid <= 1'b1;
        ack   <= 1'b1;
      end else if (!req_s && ack) begin
        ack   <= 1'b0;
      end
    end
  end
endmodule
