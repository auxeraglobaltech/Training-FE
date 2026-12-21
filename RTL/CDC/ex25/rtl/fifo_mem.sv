// ==========================================================================
//  ex25/rtl/fifo_mem.sv
//  CDC training example 25 - Asynchronous FIFO (variant C)
// ==========================================================================
module fifo_mem #(parameter int DW = 16, parameter int AW = 3) (
  input  logic          wclk,
  input  logic          we,
  input  logic [AW-1:0] waddr,
  input  logic [DW-1:0] wdata,
  input  logic [AW-1:0] raddr,
  output logic [DW-1:0] rdata
);
  logic [DW-1:0] mem [2**AW];
  always_ff @(posedge wclk) if (we) mem[waddr] <= wdata;
  assign rdata = mem[raddr];
endmodule
