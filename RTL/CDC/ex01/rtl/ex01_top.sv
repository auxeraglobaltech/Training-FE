// ==========================================================================
//  ex01/rtl/ex01_top.sv
//  CDC training example 01 - Link-up status into the system domain
// ==========================================================================
module ex01_top (
  input  logic       clk_phy,
  input  logic       rst_phy_n,
  input  logic       clk_sys,
  input  logic       rst_sys_n,
  input  logic       rx_aligned,
  input  logic       tx_req,
  input  logic [7:0] tx_data,
  output logic       tx_valid,
  output logic [7:0] tx_q,
  output logic       link_err
);
  logic link_up;

  phy_link_mon u_mon (
    .clk_phy   (clk_phy),
    .rst_phy_n (rst_phy_n),
    .rx_aligned(rx_aligned),
    .link_up   (link_up)
  );

  // Traffic is only forwarded once the link is up.
  always_ff @(posedge clk_sys or negedge rst_sys_n) begin
    if (!rst_sys_n) begin
      tx_valid <= 1'b0;
      tx_q     <= '0;
      link_err <= 1'b0;
    end else begin
      tx_valid <= tx_req & link_up;
      if (tx_req & link_up) tx_q <= tx_data;
      link_err <= tx_req & ~link_up;
    end
  end
endmodule
