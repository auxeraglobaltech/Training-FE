// ==========================================================================
//  ex37/rtl/soc_rst.sv
//  CDC training example 37 - Mini-SoC UART subsystem (capstone)
// ==========================================================================
module soc_rst (
  input  logic clk_cpu,
  input  logic clk_aon,
  input  logic por_n,
  output logic rst_cpu_n,
  output logic rst_io_n,
  output logic rst_aon_n
);
  cdc_reset_sync u_rs_cpu (.clk(clk_cpu), .rst_async_n(por_n), .rst_sync_n(rst_cpu_n));
  cdc_reset_sync u_rs_io  (.clk(clk_cpu), .rst_async_n(por_n), .rst_sync_n(rst_io_n));
  cdc_reset_sync u_rs_aon (.clk(clk_aon), .rst_async_n(por_n), .rst_sync_n(rst_aon_n));
endmodule
