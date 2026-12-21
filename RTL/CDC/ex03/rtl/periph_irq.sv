// ==========================================================================
//  ex03/rtl/periph_irq.sv
//  CDC training example 03 - Peripheral interrupt status/clear registers
// ==========================================================================
module periph_irq (
  input  logic       clk_per,
  input  logic       rst_per_n,
  input  logic [3:0] evt,          // single-cycle event strobes
  input  logic [3:0] w1c_clear,    // write-1-to-clear from register block
  output logic [3:0] irq_status
);
  always_ff @(posedge clk_per or negedge rst_per_n) begin
    if (!rst_per_n) irq_status <= '0;
    else            irq_status <= (irq_status & ~w1c_clear) | evt;
  end
endmodule
