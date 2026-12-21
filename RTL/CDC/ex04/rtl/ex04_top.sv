// ==========================================================================
//  ex04/rtl/ex04_top.sv
//  CDC training example 04 - DMA busy flag polled by the CPU
// ==========================================================================
module ex04_top (
  input  logic clk_dma,
  input  logic rst_dma_n,
  input  logic clk_cpu,
  input  logic rst_cpu_n,
  input  logic dma_start,
  input  logic dma_done,
  input  logic cpu_kick,
  output logic kick_accepted,
  output logic kick_blocked
);
  // ---------------- DMA domain ----------------
  logic dma_busy;
  always_ff @(posedge clk_dma or negedge rst_dma_n) begin
    if (!rst_dma_n)     dma_busy <= 1'b0;
    else if (dma_start) dma_busy <= 1'b1;
    else if (dma_done)  dma_busy <= 1'b0;
  end

  // ---------------- CPU domain ----------------
  // Re-time busy into the CPU clock before using it.
  logic busy_cpu;
  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) busy_cpu <= 1'b0;
    else            busy_cpu <= dma_busy;
  end

  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) begin
      kick_accepted <= 1'b0;
      kick_blocked  <= 1'b0;
    end else begin
      kick_accepted <= cpu_kick & ~busy_cpu;
      kick_blocked  <= cpu_kick &  busy_cpu;
    end
  end
endmodule
