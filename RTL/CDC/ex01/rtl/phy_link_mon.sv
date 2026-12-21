// ==========================================================================
//  ex01/rtl/phy_link_mon.sv
//  CDC training example 01 - Link-up status into the system domain
// ==========================================================================
module phy_link_mon (
  input  logic clk_phy,
  input  logic rst_phy_n,
  input  logic rx_aligned,
  output logic link_up
);
  logic [7:0] good_cnt;

  always_ff @(posedge clk_phy or negedge rst_phy_n) begin
    if (!rst_phy_n) begin
      good_cnt <= '0;
      link_up  <= 1'b0;
    end else if (!rx_aligned) begin
      good_cnt <= '0;
      link_up  <= 1'b0;
    end else if (good_cnt != 8'hFF) begin
      good_cnt <= good_cnt + 8'd1;
    end else begin
      link_up  <= 1'b1;
    end
  end
endmodule
