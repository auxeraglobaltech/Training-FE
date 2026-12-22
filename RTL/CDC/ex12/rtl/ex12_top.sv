// ==========================================================================
//  ex12/rtl/ex12_top.sv
//  CDC training example 12 - Two-flag start condition for a crypto core
// ==========================================================================
module ex12_top (
  input  logic clk_host,
  input  logic rst_host_n,
  input  logic clk_crypto,
  input  logic rst_crypto_n,
  input  logic key_load,
  input  logic msg_load,
  input  logic job_done,
  output logic start,
  output logic busy
);
  // ---------------- host domain ----------------
  logic key_valid, msg_valid;
  always_ff @(posedge clk_host or negedge rst_host_n) begin
    if (!rst_host_n) begin
      key_valid <= 1'b0;
      msg_valid <= 1'b0;
    end else begin
      if (key_load) key_valid <= 1'b1;
      if (msg_load) msg_valid <= 1'b1;
      if (job_done) begin
        key_valid <= 1'b0;
        msg_valid <= 1'b0;
      end
    end
  end

  // ---------------- crypto domain ----------------
  logic key_valid_c, msg_valid_c;

  cdc_sync_2ff u_sync_key (
    .clk_dst(clk_crypto), .rst_dst_n(rst_crypto_n),
    .d_async(key_valid),  .q_sync(key_valid_c)
  );
  cdc_sync_2ff u_sync_msg (
    .clk_dst(clk_crypto), .rst_dst_n(rst_crypto_n),
    .d_async(msg_valid),  .q_sync(msg_valid_c)
  );

  logic both_q;
  always_ff @(posedge clk_crypto or negedge rst_crypto_n) begin
    if (!rst_crypto_n) begin
      both_q <= 1'b0;
      start  <= 1'b0;
      busy   <= 1'b0;
    end else begin
      both_q <= key_valid_c & msg_valid_c;
      start  <= key_valid_c & msg_valid_c & ~both_q;
      if (key_valid_c & msg_valid_c & ~both_q) busy <= 1'b1;
      else if (!key_valid_c && !msg_valid_c)   busy <= 1'b0;
    end
  end
endmodule
