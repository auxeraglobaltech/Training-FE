// ==========================================================================
//  ex26/rtl/ex26_top.sv
//  CDC training example 26 - Asynchronous FIFO (variant D)
// ==========================================================================
module ex26_top (
  input  logic        wclk,
  input  logic        wrst_n,
  input  logic        rclk,
  input  logic        rrst_n,
  input  logic        winc,
  input  logic [15:0] wdata,
  output logic        wfull,
  input  logic        rinc,
  output logic [15:0] rdata,
  output logic        rempty
);
  async_fifo #(.DW(16), .AW(3)) u_fifo (
    .wclk, .wrst_n, .winc, .wdata, .wfull,
    .rclk, .rrst_n, .rinc, .rdata, .rempty
  );
endmodule
