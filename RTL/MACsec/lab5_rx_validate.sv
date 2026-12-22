// Day 5 lab - walk the RX decision flow with directed scenarios
// xrun -sv macsec_pkg.sv lab5_rx_validate.sv
module lab5_rx_validate;
  import macsec_pkg::*;
  macsec_tx_model tx;
  macsec_rx_model rx;
  bytes_t plain;
  int fails;

  task automatic fresh(vf_e vf = VF_STRICT, bit rp = 1, int win = 0);
    bytes_t k = hex("AD7A2BD03EAC835A6F620FDCB506B345");
    tx = new(); rx = new();
    tx.sci = 64'h0011223344550001; rx.sci = tx.sci;
    tx.sa[0].set_key(k); rx.sa[0].set_key(k);
    rx.vf = vf; rx.replay_protect = rp; rx.replay_window = 32'(win);
  endtask

  task automatic expect_rx(string name, bytes_t m, rx_res_e exp, bit exp_dlv);
    bit d; bytes_t o; rx_res_e r;
    r = rx.validate(m, d, o);
    if (r == exp && d == exp_dlv) $display("PASS  %-52s %-11s %s", name, r.name(), d ? "deliver" : "drop");
    else begin fails++; $display("FAIL  %-52s got %s/%0d exp %s/%0d", name, r.name(), d, exp.name(), exp_dlv); end
    if (r == R_OK && !same(o, plain)) begin fails++; $display("FAIL  %s: data mismatch", name); end
  endtask

  function automatic bytes_t flip(bytes_t m, int i, bit [7:0] mask = 8'h01);
    m[i] ^= mask; return m;
  endfunction

  bytes_t m [8];
  initial begin
    plain = hex({"D609B1F056637A0D46DF998D0800",
                 "000102030405060708090A0B0C0D0E0F101112131415161718191A1B1C1D1E1F",
                 "202122232425262728292A2B2C2D2E2F"});
    $display("--- strict mode, replay window 0");
    fresh();
    foreach (m[i]) m[i] = tx.protect_frame(plain);          // PN 1..8
    expect_rx("PN 1, good",                             m[0], R_OK, 1);
    expect_rx("PN 1 again (replay)",                    m[0], R_LATE, 0);
    expect_rx("PN 3, PN 2 was lost",                    m[2], R_OK, 1);
    expect_rx("PN 2 arrives late",                      m[1], R_LATE, 0);
    expect_rx("PN 4, one payload bit flipped",          flip(m[3], 40), R_NOTVALID, 0);
    expect_rx("PN 4 good copy: bad frame moved no state", m[3], R_OK, 1);
    expect_rx("DA bit flipped (DA is in the AAD)",      flip(m[4], 0), R_NOTVALID, 0);
    expect_rx("last ICV bit flipped",                   flip(m[4], m[4].size()-1), R_NOTVALID, 0);
    expect_rx("V bit set",                              flip(m[4], 14, 8'h80), R_BADTAG, 0);
    expect_rx("ES and SC both set",                     flip(m[4], 14, 8'h40), R_BADTAG, 0);
    expect_rx("AN 1, no such SA",                       flip(m[4], 14, 8'h01), R_NOSAERR, 0);
    expect_rx("wrong SCI",                              flip(m[4], 27), R_NOSAERR, 0);
    expect_rx("E=1 C=0 is reserved for the KaY",        flip(m[4], 14, 8'h04), R_KAY, 0);
    expect_rx("plain frame",                            plain, R_NOTAG, 0);

    $display("--- check mode: C bit decides");
    fresh(VF_CHECK, 0);
    m[0] = tx.protect_frame(plain);
    tx.encrypt = 0; m[1] = tx.protect_frame(plain);
    expect_rx("encrypted, bad ICV",                     flip(m[0], 40), R_NOTVALID, 0);
    expect_rx("integrity only, bad ICV",                flip(m[1], 40), R_INVALID, 1);
    expect_rx("integrity only, unknown AN",             flip(m[1], 14, 8'h01), R_NOSA, 1);
    expect_rx("plain frame",                            plain, R_UNTAGGED, 1);

    $display("--- replay window 2");
    fresh(VF_STRICT, 1, 2);
    foreach (m[i]) m[i] = tx.protect_frame(plain);
    expect_rx("PN 6 first: lowest acceptable becomes 5", m[5], R_OK, 1);
    expect_rx("PN 5, on the edge",                      m[4], R_OK, 1);
    expect_rx("PN 4, just outside",                     m[3], R_LATE, 0);
    expect_rx("PN 5 AGAIN: duplicate inside the window", m[4], R_OK, 1);

    $display("--- replay protection off: late frames are only counted");
    fresh(VF_STRICT, 0, 0);
    foreach (m[i]) m[i] = tx.protect_frame(plain);
    expect_rx("PN 3",                                   m[2], R_OK, 1);
    expect_rx("PN 1 late but delivered",                m[0], R_DELAYED, 1);

    $display("%0d failure(s)", fails);
    if (fails) $fatal(1, "lab5 failed");
    $finish;
  end
endmodule
