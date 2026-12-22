// ==========================================================================
//  ex11/rtl/ptr_gen.sv
//  CDC training example 11 - Gray-coded write pointer for a rate monitor
// ==========================================================================
module ptr_gen (
  input  logic       clk_w,
  input  logic       rst_w_n,
  input  logic       inc,
  output logic [4:0] ptr_bin,
  output logic [4:0] ptr_gray
);
  always_ff @(posedge clk_w or negedge rst_w_n) begin
    if (!rst_w_n)  ptr_bin <= '0;
    else if (inc)  ptr_bin <= ptr_bin + 5'd1;
  end

  assign ptr_gray = ptr_bin ^ (ptr_bin >> 1);
endmodule
