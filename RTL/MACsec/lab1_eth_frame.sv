// Day 1 lab - build Ethernet frames, add FCS, break them on purpose
// xrun -sv macsec_pkg.sv lab1_eth_frame.sv
module lab1_eth_frame;
  import macsec_pkg::*;
  int n_ok, n_bad, n_pad, n_vlan;

  initial begin
    static eth_frame f = new();
    bytes_t w, chk;

    // 1. The classic CRC-32 check value: "123456789" -> CBF43926
    chk = hex("313233343536373839");
    if (crc32(chk) != 32'hCBF43926) $fatal(1, "crc32 is wrong: %08x", crc32(chk));
    $display("CRC-32 check value OK");

    // 2. A 28-byte ARP payload is too short, so the MAC pads it
    if (!f.randomize() with { etype == 16'h0806; plen == 28; has_vlan == 0; err == ETH_OK; })
      $fatal(1, "randomize failed");
    w = f.wire_bytes();
    $display("ARP frame: %0d bytes on the wire (payload 28, padded to 46)", w.size());
    $display("  %s", to_hex(w));
    if (w.size() != 64 || !fcs_ok(w)) $fatal(1, "bad padding or FCS");

    // 3. Random traffic, with a self-check that errors are really errors
    repeat (500) begin
      bit good;
      if (!f.randomize()) $fatal(1, "randomize failed");
      w    = f.wire_bytes();
      good = fcs_ok(w) && w.size() >= 64 && w.size() <= 1518 + 4*f.has_vlan;
      if (good != (f.err == ETH_OK))
        $error("classification mismatch: err=%s size=%0d", f.err.name(), w.size());
      if (good) n_ok++; else n_bad++;
      if (good && f.plen < 46 - 4*f.has_vlan) n_pad++;
      if (good && f.has_vlan) n_vlan++;
    end
    $display("500 random frames: %0d good (%0d padded, %0d VLAN), %0d broken on purpose",
             n_ok, n_pad, n_vlan, n_bad);
    $finish;
  end
endmodule
