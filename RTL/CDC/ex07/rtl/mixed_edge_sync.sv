// ==========================================================================
//  ex07/rtl/mixed_edge_sync.sv
//  CDC training example 07 - Error flag sent to a safety monitor
// ==========================================================================
// Two-stage synchronizer, stage 2 on the opposite edge to reduce latency.
module mixed_edge_sync (
  input  logic clk,
  input  logic rst_n,
  input  logic d,
  output logic q
);
  logic s1;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) s1 <= 1'b0;
    else        s1 <= d;
  end
  always_ff @(negedge clk or negedge rst_n) begin
    if (!rst_n) q <= 1'b0;
    else        q <= s1;
  end
endmodule
