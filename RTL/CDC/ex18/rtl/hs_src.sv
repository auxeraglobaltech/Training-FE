// ==========================================================================
//  ex18/rtl/hs_src.sv
//  CDC training example 18 - Configuration word transfer with 4-phase handshake
// ==========================================================================
module hs_src (
  input  logic        clk_s,
  input  logic        rst_s_n,
  input  logic        send,
  input  logic [31:0] send_data,
  input  logic        ack_async,
  output logic        req,
  output logic [31:0] data,
  output logic        ready
);
  typedef enum logic [1:0] {IDLE, WAIT_ACK, WAIT_ACK_LOW} st_t;
  st_t  st;
  logic ack_s;

  cdc_sync_2ff u_sync_ack (
    .clk_dst(clk_s), .rst_dst_n(rst_s_n), .d_async(ack_async), .q_sync(ack_s)
  );

  assign ready = (st == IDLE);

  always_ff @(posedge clk_s or negedge rst_s_n) begin
    if (!rst_s_n) begin
      st   <= IDLE;
      req  <= 1'b0;
      data <= '0;
    end else begin
      case (st)
        IDLE:         if (send)   begin data <= send_data; req <= 1'b1; st <= WAIT_ACK; end
        WAIT_ACK:     if (ack_s)  begin req  <= 1'b0;                  st <= WAIT_ACK_LOW; end
        WAIT_ACK_LOW: if (!ack_s) begin                                 st <= IDLE; end
        default:                  st <= IDLE;
      endcase
    end
  end
endmodule
