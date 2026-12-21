// ==========================================================================
//  ex11/rtl/ex11_top.sv
//  CDC training example 11 - Gray-coded write pointer for a rate monitor
// ==========================================================================
module ex11_top (
  input  logic       clk_w,
  input  logic       rst_w_n,
  input  logic       clk_r,
  input  logic       rst_r_n,
  input  logic       inc,
  output logic [4:0] wptr_r_bin
);
  logic [4:0] ptr_bin, ptr_gray, gray_r;

  ptr_gen u_ptr (.clk_w, .rst_w_n, .inc, .ptr_bin, .ptr_gray);

  cdc_sync_2ff #(.WIDTH(5)) u_sync (
    .clk_dst  (clk_r),
    .rst_dst_n(rst_r_n),
    .d_async  (ptr_gray),
    .q_sync   (gray_r)
  );

  always_ff @(posedge clk_r or negedge rst_r_n) begin
    if (!rst_r_n) wptr_r_bin <= '0;
    else for (int i = 0; i < 5; i++) wptr_r_bin[i] <= ^(gray_r >> i);
  end
endmodule
