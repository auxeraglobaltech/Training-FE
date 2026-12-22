// Day 7 lab - hunt eight planted bugs in macsec_rx_dut with a UVM bench
// xrun -uvm -sv macsec_pkg.sv macsec_rx_dut.sv macsec_uvm_pkg.sv lab7_tb.sv +BUG=0
// +BUG=0 is the clean DUT and must print "LAB7 RESULT: PASS".
// +BUG=1..8 each turn on one planted bug; the full test must FAIL on every one.
module lab7_tb;
  import uvm_pkg::*;
  import macsec_uvm_pkg::*;

  logic clk = 0, rst_n = 0;
  always #5 clk = ~clk;

  rx_if vif (clk, rst_n);

  macsec_rx_dut dut (
    .clk, .rst_n,
    .cfg_we      (vif.cfg_we),   .cfg_addr  (vif.cfg_addr), .cfg_wdata (vif.cfg_wdata),
    .s_tvalid    (vif.s_tvalid), .s_tready  (vif.s_tready), .s_tdata   (vif.s_tdata),
    .s_tkeep     (vif.s_tkeep),  .s_tlast   (vif.s_tlast),
    .m_tvalid    (vif.m_tvalid), .m_tready  (vif.m_tready), .m_tdata   (vif.m_tdata),
    .m_tkeep     (vif.m_tkeep),  .m_tlast   (vif.m_tlast),
    .stat_valid  (vif.stat_valid), .stat_code (vif.stat_code), .stat_deliver (vif.stat_deliver),
    .cnt         (vif.cnt)
  );

  // Downstream back-pressure, ready 80% of the time, changes #1 after the edge
  always @(posedge clk) begin #1 vif.m_tready = ($urandom_range(9) < 8); end

  initial begin
    repeat (5) @(posedge clk);
    #1 rst_n = 1;
  end

  initial begin
    uvm_config_db #(virtual rx_if)::set(null, "*", "vif", vif);
    run_test("mx_full_test");
  end
endmodule
