// Enumerates every RX explorer combination with REAL frames through
// macsec_rx_model and prints one line per combination. check_rx_explorer.js
// runs the page's JavaScript on the same combinations and compares.
// xrun -sv ../macsec_pkg.sv rx_explorer_check.sv
module rx_explorer_check;
  import macsec_pkg::*;
  initial begin
    string  vfs [3] = '{"disabled", "check", "strict"};
    string  ecs [3] = '{"11", "00", "10"};
    string  pns [3] = '{"new", "window", "old"};
    int     pn_of [3] = '{11, 8, 3};          // after warm-up: next PN 11, lowest PN 7
    bytes_t k = hex("AD7A2BD03EAC835A6F620FDCB506B345");
    bytes_t plain = hex({"D609B1F056637A0D46DF998D0800",
                         "000102030405060708090A0B0C0D0E0F101112131415161718191A1B1C1D1E1F",
                         "202122232425262728292A2B2C2D2E2F"});
    for (int vf = 0; vf < 3; vf++)
    for (int tg = 0; tg < 2; tg++)
    for (int br = 0; br < 2; br++)
    for (int ec = 0; ec < 3; ec++)
    for (int sa = 0; sa < 2; sa++)
    for (int pn = 0; pn < 3; pn++)
    for (int rp = 0; rp < 2; rp++)
    for (int iv = 0; iv < 2; iv++) begin
      macsec_tx_model te = new(), ti = new();
      macsec_rx_model rx = new();
      bytes_t me [13], mi [13], m, o;
      bit d; rx_res_e r;
      te.sci = 64'h0011223344550001; ti.sci = te.sci; rx.sci = te.sci;
      te.sa[0].set_key(k); ti.sa[0].set_key(k); ti.encrypt = 0; rx.sa[0].set_key(k);
      rx.vf = vf_e'(vf); rx.replay_protect = rp; rx.replay_window = 4;
      for (int i = 1; i <= 12; i++) begin me[i] = te.protect_frame(plain); mi[i] = ti.protect_frame(plain); end
      for (int i = 1; i <= 10; i++) void'(rx.validate(me[i], d, o));   // warm-up, C=1 so always checked
      if (rx.sa[0].next_pn != 11 || rx.sa[0].lowest_pn != 7) $fatal(1, "warm-up state wrong");
      m = (ec == 1) ? mi[pn_of[pn]] : me[pn_of[pn]];
      if (ec == 2) m[14] ^= 8'h04;                          // E=1, C=0
      if (iv)      m[m.size()-1] ^= 8'h01;                  // bad ICV
      if (br)      m[14] ^= 8'h80;                          // V bit: broken SecTAG
      if (!sa)     rx.sa[0].in_use = 0;
      if (!tg)     m = plain;
      r = rx.validate(m, d, o);
      $display("COMBO %s %0d %0d %s %0d %s %0d %s %s %0d", vfs[vf], tg, br, ecs[ec], sa, pns[pn], rp,
               iv ? "bad" : "good", r.name(), d);
    end
    $finish;
  end
endmodule
