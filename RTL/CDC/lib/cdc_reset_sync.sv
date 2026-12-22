// ============================================================================
//  lib/cdc_reset_sync.sv
//  Reset synchronizer: asynchronous assertion, synchronous de-assertion.
//  Two flops with D of the first tied to 1. rst_async_n must only drive these
//  flops; all functional logic uses rst_sync_n.
// ============================================================================
module cdc_reset_sync (
  input  logic clk,
  input  logic rst_async_n,
  output logic rst_sync_n
);
  logic rst_meta;

  always_ff @(posedge clk or negedge rst_async_n) begin
    if (!rst_async_n) begin
      rst_meta   <= 1'b0;
      rst_sync_n <= 1'b0;
    end else begin
      rst_meta   <= 1'b1;
      rst_sync_n <= rst_meta;
    end
  end
endmodule
