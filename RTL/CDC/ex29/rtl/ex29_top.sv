// ==========================================================================
//  ex29/rtl/ex29_top.sv
//  CDC training example 29 - Watchdog and software reset for an accelerator
// ==========================================================================
module ex29_top (
  input  logic       clk_cfg,
  input  logic       rst_cfg_n,
  input  logic       clk_acc,
  input  logic       rst_acc_n,
  input  logic       sw_rst_wr,
  input  logic       sw_rst_val,
  input  logic       wdt_kick,
  input  logic       acc_go,
  output logic [7:0] acc_cnt,
  output logic       acc_alive
);
  // ---------------- config domain ----------------
  logic       sw_rst;
  logic [9:0] wdt;
  logic       wdt_bite;

  always_ff @(posedge clk_cfg or negedge rst_cfg_n) begin
    if (!rst_cfg_n)     sw_rst <= 1'b0;
    else if (sw_rst_wr) sw_rst <= sw_rst_val;
  end

  always_ff @(posedge clk_cfg or negedge rst_cfg_n) begin
    if (!rst_cfg_n) begin
      wdt      <= '0;
      wdt_bite <= 1'b0;
    end else begin
      wdt      <= wdt_kick ? '0 : wdt + 10'd1;
      wdt_bite <= (wdt == 10'h3FF);
    end
  end

  // ---------------- accelerator reset ----------------
  wire acc_rst_n = rst_acc_n & ~sw_rst & ~wdt_bite;

  always_ff @(posedge clk_acc or negedge acc_rst_n) begin
    if (!acc_rst_n) begin
      acc_cnt   <= '0;
      acc_alive <= 1'b0;
    end else begin
      acc_alive <= 1'b1;
      if (acc_go) acc_cnt <= acc_cnt + 8'd1;
    end
  end
endmodule
