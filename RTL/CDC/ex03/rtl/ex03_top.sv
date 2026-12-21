// ==========================================================================
//  ex03/rtl/ex03_top.sv
//  CDC training example 03 - Peripheral interrupt status/clear registers
// ==========================================================================
module ex03_top (
  input  logic        clk_per,
  input  logic        rst_per_n,
  input  logic        clk_cpu,
  input  logic        rst_cpu_n,
  input  logic [3:0]  evt,
  input  logic        psel,
  input  logic        pwrite,
  input  logic [3:0]  paddr,
  input  logic [31:0] pwdata,
  output logic [31:0] prdata,
  output logic        irq
);
  logic [3:0] irq_status, w1c_clear;
  logic [3:0] irq_mask;

  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n)                          irq_mask <= '0;
    else if (psel && pwrite && paddr == 4'h4) irq_mask <= pwdata[3:0];
  end

  periph_irq u_per (
    .clk_per, .rst_per_n, .evt, .w1c_clear, .irq_status
  );

  cpu_regif u_reg (
    .clk_cpu, .rst_cpu_n, .psel, .pwrite, .paddr, .pwdata, .prdata,
    .irq_status, .irq_mask, .w1c_clear, .irq
  );
endmodule
