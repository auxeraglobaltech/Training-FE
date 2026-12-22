// ==========================================================================
//  ex10/rtl/ev_counter.sv
//  CDC training example 10 - Event counter read by a performance monitor
// ==========================================================================
module ev_counter (
  input  logic       clk_ev,
  input  logic       rst_ev_n,
  input  logic       ev,
  output logic [7:0] count
);
  always_ff @(posedge clk_ev or negedge rst_ev_n) begin
    if (!rst_ev_n) count <= '0;
    else if (ev)   count <= count + 8'd1;
  end
endmodule
