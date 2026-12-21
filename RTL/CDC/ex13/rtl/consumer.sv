// ==========================================================================
//  ex13/rtl/consumer.sv
//  CDC training example 13 - Shared enable for two consumer blocks
// ==========================================================================
module consumer (
  input  logic clk,
  input  logic rst_n,
  input  logic en_async,
  output logic en_sync,
  output logic [3:0] beat
);
  cdc_sync_2ff u_sync (
    .clk_dst(clk), .rst_dst_n(rst_n), .d_async(en_async), .q_sync(en_sync)
  );

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n)       beat <= '0;
    else if (en_sync) beat <= beat + 4'd1;
    else              beat <= '0;
  end
endmodule
