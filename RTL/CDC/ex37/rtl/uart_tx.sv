// ==========================================================================
//  ex37/rtl/uart_tx.sv
//  CDC training example 37 - Mini-SoC UART subsystem (capstone)
// ==========================================================================
module uart_tx (
  input  logic        clk_io,
  input  logic        rst_io_n,
  input  logic [15:0] baud_div,
  input  logic        fifo_rempty,
  input  logic [7:0]  fifo_rdata,
  output logic        fifo_rinc,
  output logic        txd,
  output logic        tx_done
);
  logic [15:0] baud_cnt;
  logic [3:0]  bit_idx;
  logic [9:0]  shreg;
  logic        busy;

  always_ff @(posedge clk_io or negedge rst_io_n) begin
    if (!rst_io_n) begin
      baud_cnt  <= '0;
      bit_idx   <= '0;
      shreg     <= '1;
      busy      <= 1'b0;
      fifo_rinc <= 1'b0;
      tx_done   <= 1'b0;
    end else begin
      fifo_rinc <= 1'b0;
      if (!busy) begin
        if (!fifo_rempty) begin
          shreg     <= {1'b1, fifo_rdata, 1'b0};
          fifo_rinc <= 1'b1;
          busy      <= 1'b1;
          tx_done   <= 1'b0;
          baud_cnt  <= baud_div;
          bit_idx   <= '0;
        end
      end else if (baud_cnt == 0) begin
        baud_cnt <= baud_div;
        shreg    <= {1'b1, shreg[9:1]};
        bit_idx  <= bit_idx + 4'd1;
        if (bit_idx == 4'd9) begin
          busy    <= 1'b0;
          tx_done <= 1'b1;
        end
      end else begin
        baud_cnt <= baud_cnt - 16'd1;
      end
    end
  end

  assign txd = shreg[0];
endmodule
