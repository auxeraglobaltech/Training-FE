// ==========================================================================
//  ex34/rtl/icg_latch.sv
//  CDC training example 34 - Clock gating for an idle-able engine
// ==========================================================================
// Latch-based integrated clock gate (behavioural model of a library ICG).
module icg_latch (
  input  logic clk,
  input  logic en,
  input  logic test_en,
  output logic gclk
);
  logic en_l;
  always_latch if (!clk) en_l = en | test_en;
  assign gclk = clk & en_l;
endmodule
