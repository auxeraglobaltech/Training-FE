// ==========================================================================
//  ex03/rtl/cpu_regif.sv
//  CDC training example 03 - Peripheral interrupt status/clear registers
// ==========================================================================
module cpu_regif (
  input  logic        clk_cpu,
  input  logic        rst_cpu_n,
  input  logic        psel,
  input  logic        pwrite,
  input  logic [3:0]  paddr,
  input  logic [31:0] pwdata,
  output logic [31:0] prdata,
  input  logic [3:0]  irq_status,
  input  logic [3:0]  irq_mask,
  output logic [3:0]  w1c_clear,
  output logic        irq
);
  // Read mux
  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) prdata <= '0;
    else if (psel && !pwrite) begin
      case (paddr)
        4'h0:    prdata <= {28'd0, irq_status};
        4'h4:    prdata <= {28'd0, irq_mask};
        default: prdata <= '0;
      endcase
    end
  end

  // Write-1-to-clear strobe
  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) w1c_clear <= '0;
    else            w1c_clear <= (psel && pwrite && paddr == 4'h0) ? pwdata[3:0] : 4'd0;
  end

  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) irq <= 1'b0;
    else            irq <= |(irq_status & irq_mask);
  end
endmodule
