// ==========================================================================
//  ex24/rtl/async_fifo.sv
//  CDC training example 24 - Asynchronous FIFO (variant B)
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

  logic [PW-1:0] wptr, wptr_nxt, rptr_w;
  logic [PW-1:0] rptr, rptr_nxt, wptr_r;

  // ---------------- write side ----------------

  assign wptr_nxt = wptr + {{(PW-1){1'b0}}, (winc & ~wfull)};

  always_ff @(posedge wclk or negedge wrst_n) begin
    if (!wrst_n) begin
      wptr  <= '0;
      wfull <= 1'b0;
    end else begin
      wptr  <= wptr_nxt;
      wfull <= (wptr_nxt[AW-1:0] == rptr_w[AW-1:0]) && (wptr_nxt[AW] != rptr_w[AW]);
    end
  end

  cdc_sync_2ff #(.WIDTH(PW)) u_sync_r2w (
    .clk_dst(wclk), .rst_dst_n(wrst_n), .d_async(rptr), .q_sync(rptr_w)
  );

  // ---------------- read side ----------------

  assign rptr_nxt = rptr + {{(PW-1){1'b0}}, (rinc & ~rempty)};

  always_ff @(posedge rclk or negedge rrst_n) begin
    if (!rrst_n) begin
      rptr   <= '0;
      rempty <= 1'b1;
    end else begin
      rptr   <= rptr_nxt;
      rempty <= (rptr_nxt == wptr_r);
    end
  end

  cdc_sync_2ff #(.WIDTH(PW)) u_sync_w2r (
    .clk_dst(rclk), .rst_dst_n(rrst_n), .d_async(wptr), .q_sync(wptr_r)
  );

  // ---------------- storage ----------------
  fifo_mem #(.DW(DW), .AW(AW)) u_mem (
    .wclk, .we(winc & ~wfull), .waddr(wptr[AW-1:0]), .wdata,
    .raddr(rptr[AW-1:0]), .rdata
  );
endmodule
