// ==========================================================================
//  ex27/rtl/ex27_top.sv
//  CDC training example 27 - Power-on reset distribution for two domains
// ==========================================================================
module ex27_top (
  input  logic       clk_a,
  input  logic       clk_b,
  input  logic       por_n,
  input  logic       go,
  output logic [2:0] state_a,
  output logic [7:0] cnt_b
);
  logic rst_a_n, rst_b_n;

  rst_ctrl u_rst (.clk_a, .clk_b, .por_n, .rst_a_n, .rst_b_n);

  // One-hot sequencer in clk_a
  always_ff @(posedge clk_a or negedge rst_a_n) begin
    if (!rst_a_n)             state_a <= 3'b001;
    else if (go)              state_a <= {state_a[1:0], state_a[2]};
  end

  // Free-running counter in clk_b
  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) cnt_b <= '0;
    else          cnt_b <= cnt_b + 8'd1;
  end
endmodule
