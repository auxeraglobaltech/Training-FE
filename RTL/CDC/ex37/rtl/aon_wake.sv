// ==========================================================================
//  ex37/rtl/aon_wake.sv
//  CDC training example 37 - Mini-SoC UART subsystem (capstone)
// ==========================================================================
module aon_wake (
  input  logic       clk_aon,
  input  logic       rst_aon_n,
  input  logic       wake_arm_async,
  input  logic       wake_pin,
  output logic [1:0] aon_state
);
  logic arm_s;

  cdc_sync_2ff u_sync_arm (
    .clk_dst(clk_aon), .rst_dst_n(rst_aon_n), .d_async(wake_arm_async), .q_sync(arm_s)
  );

  always_ff @(posedge clk_aon or negedge rst_aon_n) begin
    if (!rst_aon_n) aon_state <= 2'b00;
    else case (aon_state)
      2'b00: if (arm_s)    aon_state <= 2'b11;   // off    -> arming
      2'b11:               aon_state <= 2'b01;   // arming -> armed
      2'b01: if (wake_pin) aon_state <= 2'b10;   // armed  -> woken
      2'b10: if (arm_s)    aon_state <= 2'b11;   // woken  -> arming
      default:             aon_state <= 2'b00;
    endcase
  end
endmodule
