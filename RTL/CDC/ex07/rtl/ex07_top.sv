// ==========================================================================
//  ex07/rtl/ex07_top.sv
//  CDC training example 07 - Error flag sent to a safety monitor
// ==========================================================================
module ex07_top (
  input  logic clk_src,
  input  logic rst_src_n,
  input  logic clk_mon,
  input  logic rst_mon_n,
  input  logic ecc_err,
  input  logic parity_err,
  output logic safe_state_req,
  output logic parity_alarm
);
  logic ecc_flag, parity_flag;
  logic ecc_flag_mon, parity_flag_mon;

  err_collect u_err (
    .clk_src, .rst_src_n, .ecc_err, .parity_err, .ecc_flag, .parity_flag
  );

  cdc_sync_2ff u_sync_ecc (
    .clk_dst  (clk_src),
    .rst_dst_n(rst_src_n),
    .d_async  (ecc_flag),
    .q_sync   (ecc_flag_mon)
  );

  mixed_edge_sync u_sync_par (
    .clk  (clk_mon),
    .rst_n(rst_mon_n),
    .d    (parity_flag),
    .q    (parity_flag_mon)
  );

  always_ff @(posedge clk_mon or negedge rst_mon_n) begin
    if (!rst_mon_n) begin
      safe_state_req <= 1'b0;
      parity_alarm   <= 1'b0;
    end else begin
      safe_state_req <= ecc_flag_mon;
      parity_alarm   <= parity_flag_mon;
    end
  end
endmodule
