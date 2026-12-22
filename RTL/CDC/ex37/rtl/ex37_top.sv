// ==========================================================================
//  ex37/rtl/ex37_top.sv
//  CDC training example 37 - Mini-SoC UART subsystem (capstone)
// ==========================================================================
module ex37_top (
  input  logic        clk_cpu,
  input  logic        clk_io,
  input  logic        clk_aon,
  input  logic        por_n,
  input  logic        psel,
  input  logic        penable,
  input  logic        pwrite,
  input  logic [7:0]  paddr,
  input  logic [31:0] pwdata,
  output logic [31:0] prdata,
  input  logic        wake_pin,
  output logic        txd,
  output logic        irq
);
  logic        rst_cpu_n, rst_io_n, rst_aon_n;
  logic [15:0] baud_div;
  logic        fifo_winc, fifo_wfull, fifo_rinc, fifo_rempty;
  logic [7:0]  fifo_wdata, fifo_rdata;
  logic        tx_done, wake_arm;
  logic [1:0]  aon_state;

  soc_rst u_rst (.clk_cpu, .clk_aon, .por_n, .rst_cpu_n, .rst_io_n, .rst_aon_n);

  cpu_regs u_regs (
    .clk_cpu, .rst_cpu_n, .psel, .penable, .pwrite, .paddr, .pwdata, .prdata,
    .baud_div, .fifo_winc, .fifo_wdata, .fifo_wfull,
    .tx_done_async(tx_done), .wake_arm, .aon_state_async(aon_state), .irq
  );

  tx_fifo #(.DW(8), .AW(3)) u_fifo (
    .wclk(clk_cpu), .wrst_n(rst_cpu_n), .winc(fifo_winc), .wdata(fifo_wdata), .wfull(fifo_wfull),
    .rclk(clk_io),  .rrst_n(rst_io_n),  .rinc(fifo_rinc), .rdata(fifo_rdata), .rempty(fifo_rempty)
  );

  uart_tx u_tx (
    .clk_io, .rst_io_n, .baud_div, .fifo_rempty, .fifo_rdata, .fifo_rinc, .txd, .tx_done
  );

  aon_wake u_aon (
    .clk_aon, .rst_aon_n, .wake_arm_async(wake_arm), .wake_pin, .aon_state
  );
endmodule
