// ==========================================================================
//  ex26/rtl/async_fifo.sv
//  CDC training example 26 - Asynchronous FIFO (variant D)
// ==========================================================================
module async_fifo #(parameter int DW = 16, parameter int AW = 3) (
  input  logic          wclk,
  input  logic          wrst_n,
  input  logic          winc,
  input  logic [DW-1:0] wdata,
  output logic          wfull,
  input  logic          rclk,
  input  logic          rrst_n,
  input  logic          rinc,
  output logic [DW-1:0] rdata,
  output logic          rempty
);

  localparam int PW = AW + 1;

  logic [PW-1:0] wbin, wgray, wbin_nxt, wgray_nxt, rgray_w;
  logic [PW-1:0] rbin, rgray, rbin_nxt, rgray_nxt, wgray_r;
  logic [DW-1:0] mem_rdata;

  // ---------------- write side ----------------
  assign wbin_nxt  = wbin + {{(PW-1){1'b0}}, (winc & ~wfull)};
  assign wgray_nxt = wbin_nxt ^ (wbin_nxt >> 1);

  always_ff @(posedge wclk or negedge wrst_n) begin
    if (!wrst_n) begin
      wbin  <= '0;
      wgray <= '0;
      wfull <= 1'b0;
    end else begin
      wbin  <= wbin_nxt;
      wgray <= wgray_nxt;
      wfull <= (wgray_nxt == {~rgray_w[PW-1:PW-2], rgray_w[PW-3:0]});
    end
  end

  cdc_sync_2ff #(.WIDTH(PW)) u_sync_r2w (
    .clk_dst(wclk), .rst_dst_n(wrst_n), .d_async(rgray), .q_sync(rgray_w)
  );

  // ---------------- read side ----------------
  assign rbin_nxt  = rbin + {{(PW-1){1'b0}}, (rinc & ~rempty)};
  assign rgray_nxt = rbin_nxt ^ (rbin_nxt >> 1);

  always_ff @(posedge rclk or negedge rrst_n) begin
    if (!rrst_n) begin
      rbin   <= '0;
      rgray  <= '0;
      rempty <= 1'b1;
    end else begin
      rbin   <= rbin_nxt;
      rgray  <= rgray_nxt;
      rempty <= (rgray_nxt == wgray_r);
    end
  end

  cdc_sync_2ff #(.WIDTH(PW)) u_sync_w2r (
    .clk_dst(rclk), .rst_dst_n(rrst_n), .d_async(wgray), .q_sync(wgray_r)
  );

  // ---------------- storage ----------------
  fifo_mem #(.DW(DW), .AW(AW)) u_mem (
    .wclk, .we(winc & ~wfull), .waddr(wbin[AW-1:0]), .wdata,
    .raddr(rbin_nxt[AW-1:0]), .rdata(mem_rdata)
  );

  assign rdata = mem_rdata;
endmodule
