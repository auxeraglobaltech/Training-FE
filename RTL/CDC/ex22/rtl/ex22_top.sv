// ==========================================================================
//  ex22/rtl/ex22_top.sv
//  CDC training example 22 - Timer reload value with a load-enable mux
// ==========================================================================
module ex22_top (
  input  logic        clk_bus,
  input  logic        rst_bus_n,
  input  logic        clk_tmr,
  input  logic        rst_tmr_n,
  input  logic        reload_wr,
  input  logic [15:0] reload_wdata,
  output logic        tick
);
  // ---------------- bus domain ----------------
  logic [15:0] reload_val;
  logic        reload_upd;

  always_ff @(posedge clk_bus or negedge rst_bus_n) begin
    if (!rst_bus_n) begin
      reload_val <= 16'd1000;
      reload_upd <= 1'b0;
    end else begin
      reload_upd <= reload_wr;
      if (reload_wr) reload_val <= reload_wdata;
    end
  end

  // ---------------- timer domain ----------------
  logic [15:0] reload_tmr, cnt;

  always_ff @(posedge clk_tmr or negedge rst_tmr_n) begin
    if (!rst_tmr_n) reload_tmr <= 16'd1000;
    else            reload_tmr <= reload_upd ? reload_val : reload_tmr;
  end

  always_ff @(posedge clk_tmr or negedge rst_tmr_n) begin
    if (!rst_tmr_n) begin
      cnt  <= 16'd1000;
      tick <= 1'b0;
    end else if (cnt == 0) begin
      cnt  <= reload_tmr;
      tick <= 1'b1;
    end else begin
      cnt  <= cnt - 16'd1;
      tick <= 1'b0;
    end
  end
endmodule
