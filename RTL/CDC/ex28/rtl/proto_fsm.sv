// ==========================================================================
//  ex28/rtl/proto_fsm.sv
//  CDC training example 28 - Reset for a protocol engine
// ==========================================================================
module proto_fsm (
  input  logic       clk,
  input  logic       rst_n,
  input  logic       start,
  input  logic       done,
  output logic [3:0] state_oh
);
  localparam logic [3:0] IDLE = 4'b0001, ARM = 4'b0010, RUN = 4'b0100, FLUSH = 4'b1000;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) state_oh <= IDLE;
    else case (state_oh)
      IDLE:    if (start) state_oh <= ARM;
      ARM:                state_oh <= RUN;
      RUN:     if (done)  state_oh <= FLUSH;
      FLUSH:              state_oh <= IDLE;
      default:            state_oh <= IDLE;
    endcase
  end
endmodule
