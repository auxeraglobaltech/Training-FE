// ==========================================================================
//  ex13/rtl/ex13_top.sv
//  CDC training example 13 - Shared enable for two consumer blocks
// ==========================================================================
module ex13_top (
  input  logic       clk_a,
  input  logic       rst_a_n,
  input  logic       clk_b,
  input  logic       rst_b_n,
  input  logic       set_en,
  input  logic       clr_en,
  output logic [3:0] beat_left,
  output logic [3:0] beat_right,
  output logic       lockstep_err
);
  logic run_en;
  always_ff @(posedge clk_a or negedge rst_a_n) begin
    if (!rst_a_n)    run_en <= 1'b0;
    else if (set_en) run_en <= 1'b1;
    else if (clr_en) run_en <= 1'b0;
  end

  logic en_left, en_right;

  consumer u_left  (.clk(clk_b), .rst_n(rst_b_n), .en_async(run_en),
                    .en_sync(en_left),  .beat(beat_left));
  consumer u_right (.clk(clk_b), .rst_n(rst_b_n), .en_async(run_en),
                    .en_sync(en_right), .beat(beat_right));

  // Left and right lanes must always run in lockstep.
  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) lockstep_err <= 1'b0;
    else          lockstep_err <= lockstep_err | (beat_left != beat_right);
  end
endmodule
