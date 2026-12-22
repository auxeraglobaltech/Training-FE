// ============================================================================
//  lib/cdc_pulse_sync.sv
//  Toggle-based pulse synchronizer. A single-cycle pulse in the source domain
//  produces a single-cycle pulse in the destination domain.
//  Constraint: pulses must be spaced at least ~3 destination clocks apart.
// ============================================================================
module cdc_pulse_sync (
  input  logic clk_src,
  input  logic rst_src_n,
  input  logic pulse_src,
  input  logic clk_dst,
  input  logic rst_dst_n,
  output logic pulse_dst
);
  logic tgl_src;
  logic [2:0] tgl_dst;

  always_ff @(posedge clk_src or negedge rst_src_n) begin
    if (!rst_src_n)     tgl_src <= 1'b0;
    else if (pulse_src) tgl_src <= ~tgl_src;
  end

  always_ff @(posedge clk_dst or negedge rst_dst_n) begin
    if (!rst_dst_n) tgl_dst <= '0;
    else            tgl_dst <= {tgl_dst[1:0], tgl_src};
  end

  assign pulse_dst = tgl_dst[2] ^ tgl_dst[1];
endmodule
