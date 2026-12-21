// ==========================================================================
//  ex05/rtl/xfer_engine.sv
//  CDC training example 05 - Idle indication for a power controller
// ==========================================================================
module xfer_engine (
  input  logic clk_eng,
  input  logic rst_eng_n,
  input  logic push,
  input  logic pop,
  input  logic job_start,
  input  logic job_end,
  output logic fifo_empty,
  output logic eng_idle
);
  logic [3:0] count;

  always_ff @(posedge clk_eng or negedge rst_eng_n) begin
    if (!rst_eng_n) count <= '0;
    else case ({push, pop})
      2'b10:   count <= count + 4'd1;
      2'b01:   count <= count - 4'd1;
      default: ;
    endcase
  end

  always_ff @(posedge clk_eng or negedge rst_eng_n) begin
    if (!rst_eng_n) begin
      fifo_empty <= 1'b1;
      eng_idle   <= 1'b1;
    end else begin
      fifo_empty <= (count == 4'd0) || (count == 4'd1 && pop && !push);
      if (job_start)    eng_idle <= 1'b0;
      else if (job_end) eng_idle <= 1'b1;
    end
  end
endmodule
