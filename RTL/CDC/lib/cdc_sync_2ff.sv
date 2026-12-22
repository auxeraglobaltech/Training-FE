// ============================================================================
//  lib/cdc_sync_2ff.sv
//  N-stage flop synchronizer for a single-bit, level (quasi-static) signal.
//  WIDTH > 1 instantiates WIDTH independent synchronizers, so it is only
//  correct when the bits are independent or the bus is Gray-coded.
// ============================================================================
module cdc_sync_2ff #(
  parameter int STAGES = 2,
  parameter int WIDTH  = 1,
  parameter logic [WIDTH-1:0] RST_VAL = '0
) (
  input  logic             clk_dst,
  input  logic             rst_dst_n,
  input  logic [WIDTH-1:0] d_async,
  output logic [WIDTH-1:0] q_sync
);
  logic [WIDTH-1:0] sync_q [STAGES];

  always_ff @(posedge clk_dst or negedge rst_dst_n) begin
    if (!rst_dst_n) begin
      for (int i = 0; i < STAGES; i++) sync_q[i] <= RST_VAL;
    end else begin
      sync_q[0] <= d_async;
      for (int i = 1; i < STAGES; i++) sync_q[i] <= sync_q[i-1];
    end
  end

  assign q_sync = sync_q[STAGES-1];
endmodule
