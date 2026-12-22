// ==========================================================================
//  ex37/rtl/cpu_regs.sv
//  CDC training example 37 - Mini-SoC UART subsystem (capstone)
// ==========================================================================
module cpu_regs (
  input  logic        clk_cpu,
  input  logic        rst_cpu_n,
  input  logic        psel,
  input  logic        penable,
  input  logic        pwrite,
  input  logic [7:0]  paddr,
  input  logic [31:0] pwdata,
  output logic [31:0] prdata,
  // to/from UART
  output logic [15:0] baud_div,
  output logic        fifo_winc,
  output logic [7:0]  fifo_wdata,
  input  logic        fifo_wfull,
  input  logic        tx_done_async,
  // to/from always-on
  output logic        wake_arm,
  input  logic [1:0]  aon_state_async,
  output logic        irq
);
  wire wr = psel & penable &  pwrite;
  wire rd = psel & penable & ~pwrite;

  logic tx_done_q, irq_en;
  logic [1:0] aon_state_c;

  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) begin
      baud_div   <= 16'd26;
      irq_en     <= 1'b0;
      fifo_winc  <= 1'b0;
      fifo_wdata <= '0;
      wake_arm   <= 1'b0;
    end else begin
      fifo_winc <= 1'b0;
      wake_arm  <= 1'b0;
      if (wr) case (paddr)
        8'h00: begin fifo_wdata <= pwdata[7:0]; fifo_winc <= ~fifo_wfull; end
        8'h04: baud_div <= pwdata[15:0];
        8'h08: irq_en   <= pwdata[0];
        8'h0C: wake_arm <= pwdata[0];
        default: ;
      endcase
    end
  end

  // UART "transmit done" status
  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) tx_done_q <= 1'b0;
    else            tx_done_q <= tx_done_async;
  end

  // Always-on state (2-bit encoded: 00 off, 11 arming, 01 armed, 10 woken)
  cdc_sync_2ff #(.WIDTH(2)) u_sync_aon (
    .clk_dst(clk_cpu), .rst_dst_n(rst_cpu_n), .d_async(aon_state_async), .q_sync(aon_state_c)
  );

  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) begin
      irq    <= 1'b0;
      prdata <= '0;
    end else begin
      irq <= irq_en & (tx_done_q | (aon_state_c == 2'b10));
      if (rd) case (paddr)
        8'h10:   prdata <= {29'd0, aon_state_c, tx_done_q};
        default: prdata <= '0;
      endcase
    end
  end
endmodule
