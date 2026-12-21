// ==========================================================================
//  ex09/rtl/ex09_top.sv
//  CDC training example 09 - Operating-mode bus for a codec
// ==========================================================================
module ex09_top (
  input  logic       clk_ctl,
  input  logic       rst_ctl_n,
  input  logic       clk_codec,
  input  logic       rst_codec_n,
  input  logic       mode_wr,
  input  logic [3:0] mode_wdata,
  output logic [3:0] active_mode,
  output logic       illegal_mode
);
  // ---------------- control domain ----------------
  // Legal modes: 4'b0001 (IDLE), 4'b0010 (RX), 4'b0100 (TX), 4'b1000 (LOOP)
  logic [3:0] mode_ctl;
  always_ff @(posedge clk_ctl or negedge rst_ctl_n) begin
    if (!rst_ctl_n)   mode_ctl <= 4'b0001;
    else if (mode_wr) mode_ctl <= mode_wdata;
  end

  // ---------------- codec domain ----------------
  logic [3:0] mode_codec;
  cdc_sync_2ff #(.WIDTH(4), .RST_VAL(4'b0001)) u_sync_mode (
    .clk_dst  (clk_codec),
    .rst_dst_n(rst_codec_n),
    .d_async  (mode_ctl),
    .q_sync   (mode_codec)
  );

  always_ff @(posedge clk_codec or negedge rst_codec_n) begin
    if (!rst_codec_n) begin
      active_mode  <= 4'b0001;
      illegal_mode <= 1'b0;
    end else begin
      active_mode  <= mode_codec;
      illegal_mode <= !(mode_codec inside {4'b0001, 4'b0010, 4'b0100, 4'b1000});
    end
  end
endmodule
