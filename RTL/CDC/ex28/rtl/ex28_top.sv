// ==========================================================================
//  ex28/rtl/ex28_top.sv
//  CDC training example 28 - Reset for a protocol engine
// ==========================================================================
module ex28_top (
  input  logic       clk_sys,
  input  logic       clk_proto,
  input  logic       por_n,
  input  logic       start,
  input  logic       done,
  output logic [3:0] state_oh,
  output logic [7:0] beat_cnt,
  output logic [7:0] sys_cnt
);
  // System domain reset
  logic rst_sys_n;
  cdc_reset_sync u_rs_sys (.clk(clk_sys), .rst_async_n(por_n), .rst_sync_n(rst_sys_n));

  always_ff @(posedge clk_sys or negedge rst_sys_n) begin
    if (!rst_sys_n) sys_cnt <= '0;
    else            sys_cnt <= sys_cnt + 8'd1;
  end

  // Protocol engine
  proto_fsm u_fsm (
    .clk(clk_proto), .rst_n(por_n), .start, .done, .state_oh
  );

  // Beat counter for the protocol engine
  always_ff @(posedge clk_proto or negedge rst_sys_n) begin
    if (!rst_sys_n)       beat_cnt <= '0;
    else if (state_oh[2]) beat_cnt <= beat_cnt + 8'd1;
  end
endmodule
