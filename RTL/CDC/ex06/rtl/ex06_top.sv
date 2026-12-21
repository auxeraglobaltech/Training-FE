// ==========================================================================
//  ex06/rtl/ex06_top.sv
//  CDC training example 06 - Hand-written request synchronizer
// ==========================================================================
module ex06_top (
  input  logic clk_a,
  input  logic rst_a_n,
  input  logic clk_b,
  input  logic rst_b_n,
  input  logic set_req,
  input  logic clr_req,
  input  logic set_hold,
  input  logic clr_hold,
  input  logic en_b,
  output logic req_b,
  output logic hold_b_n,
  output logic early_seen
);
  logic req_a, hold_a;

  always_ff @(posedge clk_a or negedge rst_a_n) begin
    if (!rst_a_n) begin
      req_a  <= 1'b0;
      hold_a <= 1'b0;
    end else begin
      if (set_req)       req_a  <= 1'b1;
      else if (clr_req)  req_a  <= 1'b0;
      if (set_hold)      hold_a <= 1'b1;
      else if (clr_hold) hold_a <= 1'b0;
    end
  end

  req_rx u_rx (
    .clk_b, .rst_b_n, .req_a, .hold_a, .en_b, .req_b, .hold_b_n, .early_seen
  );
endmodule
