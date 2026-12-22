// ==========================================================================
//  ex33/rtl/clk_switch.sv
//  CDC training example 33 - Glitch-free clock switch
// ==========================================================================
module clk_switch (
  input  logic clk_a,
  input  logic clk_b,
  input  logic rst_n,
  input  logic sel,          // 0 = clk_a, 1 = clk_b ; quasi-static
  output logic clk_out
);
  logic a_s1, a_en, b_s1, b_en;

  // clk_a side: enable when sel==0 and clk_b side is fully off
  always_ff @(posedge clk_a or negedge rst_n) begin
    if (!rst_n) a_s1 <= 1'b1;
    else        a_s1 <= ~sel & ~b_en;
  end
  always_ff @(negedge clk_a or negedge rst_n) begin
    if (!rst_n) a_en <= 1'b1;
    else        a_en <= a_s1;
  end

  // clk_b side: enable when sel==1 and clk_a side is fully off
  always_ff @(posedge clk_b or negedge rst_n) begin
    if (!rst_n) b_s1 <= 1'b0;
    else        b_s1 <= sel & ~a_en;
  end
  always_ff @(negedge clk_b or negedge rst_n) begin
    if (!rst_n) b_en <= 1'b0;
    else        b_en <= b_s1;
  end

  assign clk_out = (clk_a & a_en) | (clk_b & b_en);
endmodule
