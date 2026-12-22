// ==========================================================================
//  ex06/rtl/req_rx.sv
//  CDC training example 06 - Hand-written request synchronizer
// ==========================================================================
module req_rx (
  input  logic clk_b,
  input  logic rst_b_n,
  input  logic req_a,        // level from domain A
  input  logic hold_a,       // level from domain A
  input  logic en_b,
  output logic req_b,
  output logic hold_b_n,
  output logic early_seen
);
  // request synchronizer
  logic req_s1, req_s2;
  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) begin
      req_s1 <= 1'b0;
      req_s2 <= 1'b0;
    end else begin
      req_s1 <= req_a;
      req_s2 <= req_s1;
    end
  end

  // Early indication for the performance counter.
  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) early_seen <= 1'b0;
    else          early_seen <= req_s1 & en_b;
  end

  assign req_b = req_s2;

  // hold synchronizer, active-low output required downstream
  logic hold_s1, hold_s2;
  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) begin
      hold_s1 <= 1'b0;
      hold_s2 <= 1'b1;
    end else begin
      hold_s1 <= hold_a;
      hold_s2 <= ~hold_s1 | ~en_b;
    end
  end

  assign hold_b_n = hold_s2;
endmodule
