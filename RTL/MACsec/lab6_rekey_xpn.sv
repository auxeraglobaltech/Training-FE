// Day 6 lab - hitless rekey, and 64-bit packet-number recovery
// xrun -sv macsec_pkg.sv lab6_rekey_xpn.sv
module lab6_rekey_xpn;
  import macsec_pkg::*;
  int fails;

  task automatic must(bit ok, string what);
    $display("%s  %s", ok ? "PASS" : "FAIL", what);
    if (!ok) fails++;
  endtask

  initial begin
    static macsec_tx_model tx = new();
    static macsec_rx_model rx = new();
    bytes_t plain, m, o, inflight [$];
    static bytes_t k0 = hex("00112233445566778899AABBCCDDEEFF");
    static bytes_t k1 = hex("FFEEDDCCBBAA99887766554433221100");
    bit d; rx_res_e r; int ok_cnt;

    plain = hex({"D609B1F056637A0D46DF998D0800",
                 "000102030405060708090A0B0C0D0E0F101112131415161718191A1B1C1D1E1F",
                 "202122232425262728292A2B2C2D2E2F"});
    tx.sci = 64'h0011223344550001; rx.sci = tx.sci;

    $display("--- rekey under traffic: RX first, then TX, then retire the old SA");
    tx.sa[0].set_key(k0); rx.sa[0].set_key(k0);
    for (int i = 0; i < 10; i++) begin
      if (i == 3) rx.sa[1].set_key(k1);                    // step 1: RX ready
      if (i == 5) begin tx.sa[1].set_key(k1); tx.an = 1; end // step 2: TX switches
      inflight.push_back(tx.protect_frame(plain));
      if (i >= 2) begin                                    // 2-frame wire delay
        r = rx.validate(inflight.pop_front(), d, o);
        if (r == R_OK) ok_cnt++;
      end
    end
    while (inflight.size()) if (rx.validate(inflight.pop_front(), d, o) == R_OK) ok_cnt++;
    rx.sa[0].in_use = 0;                                   // step 3: retire AN 0
    must(ok_cnt == 10, "all 10 frames received across the key change");

    $display("--- wrong order: TX switches before RX has the key");
    tx = new(); rx = new(); tx.sci = 1; rx.sci = 1;
    rx.sa[0].set_key(k0); tx.sa[1].set_key(k1); tx.an = 1;
    r = rx.validate(tx.protect_frame(plain), d, o);
    must(r == R_NOSAERR && !d, "frame lost with NoSAError");

    $display("--- XPN recovery");
    must(xpn_recover(64'h0_0000_0005, 32'h9)         == 64'h9, "no wrap, small PN");
    must(xpn_recover(64'h3_FFFF_FFF0, 32'h0000_0002) == 64'h4_0000_0002, "low half wrapped");
    must(xpn_recover(64'h3_FFFF_FFF0, 32'hFFFF_FFF8) == 64'h3_FFFF_FFF8, "just before the wrap");
    must(xpn_recover(64'h3_7FFF_FFF0, 32'h8000_0001) == 64'h3_8000_0001, "bit 31 sets, no carry");

    $display("--- XPN frames across the 32-bit boundary");
    tx = new(); rx = new(); tx.sci = 64'hA1; rx.sci = 64'hA1; tx.xpn = 1; rx.xpn = 1;
    tx.sa[0].set_key(k0, 64'h1_FFFF_FFFE); rx.sa[0].set_key(k0, 64'h1_FFFF_FFFE);
    tx.sa[0].ssci = 1; rx.sa[0].ssci = 1;
    tx.sa[0].salt = 96'h0123456789ABCDEF01234567; rx.sa[0].salt = tx.sa[0].salt;
    ok_cnt = 0;
    repeat (4) begin
      m = tx.protect_frame(plain);
      $display("      PN on the wire: %s", to_hex(slice(m, 16, 4)));
      if (rx.validate(m, d, o) == R_OK && same(o, plain)) ok_cnt++;
    end
    must(ok_cnt == 4, "FFFFFFFE, FFFFFFFF, 00000000, 00000001 all accepted");
    must(rx.sa[0].next_pn == 64'h2_0000_0002, "RX next PN has the right upper half");

    $display("%0d failure(s)", fails);
    if (fails) $fatal(1, "lab6 failed");
    $finish;
  end
endmodule
