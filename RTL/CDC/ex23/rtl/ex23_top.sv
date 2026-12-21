// ==========================================================================
//  ex23/rtl/ex23_top.sv
//  CDC training example 23 - Asynchronous FIFO (variant A)
// ==========================================================================
module ex23_top (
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
