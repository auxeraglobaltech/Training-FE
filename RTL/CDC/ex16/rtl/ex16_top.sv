// ==========================================================================
//  ex16/rtl/ex16_top.sv
//  CDC training example 16 - Doorbell from a mailbox to a fast core
// ==========================================================================
module ex16_top (
  input  logic       clk_mb,
  input  logic       rst_mb_n,
  input  logic       clk_core,
  input  logic       rst_core_n,
  input  logic       ring,          // 1-cycle doorbell write strobe in clk_mb
  output logic [7:0] doorbells
);
  logic ring_q;
  always_ff @(posedge clk_mb or negedge rst_mb_n) begin
    if (!rst_mb_n) ring_q <= 1'b0;
    else           ring_q <= ring;
  end

  logic ring_core;
  cdc_pulse_sync u_ps (
    .clk_src  (clk_mb),
    .rst_src_n(rst_mb_n),
    .pulse_src(ring_q),
    .clk_dst  (clk_core),
    .rst_dst_n(rst_core_n),
    .pulse_dst(ring_core)
  );

  always_ff @(posedge clk_core or negedge rst_core_n) begin
    if (!rst_core_n)    doorbells <= '0;
    else if (ring_core) doorbells <= doorbells + 8'd1;
  end
endmodule
