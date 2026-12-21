// ==========================================================================
//  ex14/rtl/gray_counter.sv
//  CDC training example 14 - Timestamp transfer using a Gray-coded counter
// ==========================================================================
module gray_counter #(parameter int W = 6) (
  input  logic         clk,
  input  logic         rst_n,
  input  logic         inc,
  output logic [W-1:0] gray_q
);
  logic [W-1:0] bin_q, bin_nxt;

  assign bin_nxt = bin_q + {{(W-1){1'b0}}, inc};

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      bin_q  <= '0;
      gray_q <= '0;
    end else begin
      bin_q  <= bin_nxt;
      gray_q <= bin_nxt ^ (bin_nxt >> 1);
    end
  end
endmodule
