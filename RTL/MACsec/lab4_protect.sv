// Day 4 lab - turn a plain frame into a MACsec frame and read it back by eye
// xrun -sv macsec_pkg.sv lab4_protect.sv
module lab4_protect;
  import macsec_pkg::*;

  task automatic show(string title, bytes_t m);
    tci_an_t t = tci_an_t'(m[14]);
    int tl = t.sc ? 16 : 8;
    int sl = m.size() - 12 - tl - 16;
    $display("\n%s  (%0d bytes)", title, m.size());
    $display("  DA %s  SA %s", to_hex(slice(m,0,6)), to_hex(slice(m,6,6)));
    $display("  SecTAG %s", to_hex(slice(m,12,tl)));
    $display("    V=%b ES=%b SC=%b SCB=%b E=%b C=%b AN=%0d  SL=%0d  PN=%0d",
             t.v, t.es, t.sc, t.scb, t.e, t.c, t.an, m[15], 32'(to_int(m,16,4)));
    $display("  Secure data (%0d) %s", sl, to_hex(slice(m,12+tl,sl)));
    $display("  ICV %s", to_hex(slice(m, m.size()-16, 16)));
  endtask

  initial begin
    static macsec_tx_model tx = new();
    bytes_t f, m;
    // DA, SA, EtherType 0800, then the user data from the IEEE 60-byte vector
    f = hex({"D609B1F056637A0D46DF998D",
             "08000F101112131415161718191A1B1C1D1E1F2021222324",
             "25262728292A2B2C2D2E2F303132333435363738393A0002"});
    tx.sci = 64'h12153524C0895E81;
    tx.an  = 2;
    tx.sa[2].set_key(hex("AD7A2BD03EAC835A6F620FDCB506B345"), 64'hB2C28465);

    m = tx.protect_frame(f);
    show("Encrypted, SCI in the tag", m);
    // Must equal the IEEE vector, from the frame level this time
    if (!same(slice(m, m.size()-16, 16), hex("4F8D55E7D3F06FD5A13C0C29B9D5B880")))
      $fatal(1, "ICV does not match the IEEE vector");
    $display("  matches the IEEE vector");

    tx.encrypt = 0;
    show("Integrity only: user data is readable", tx.protect_frame(f));
    tx.encrypt = 1; tx.conf_offset = 30;
    show("Confidentiality offset 30: first 30 bytes readable", tx.protect_frame(f));
    tx.conf_offset = 0; tx.include_sci = 0; tx.end_station = 1;
    show("No SCI, ES=1, short frame so SL is not 0", tx.protect_frame(slice(f, 0, 40)));

    // The last legal packet number, then nothing
    tx.sa[2].next_pn = 64'hFFFF_FFFF;
    m = tx.protect_frame(f);
    if (m.size() == 0) $fatal(1, "PN FFFFFFFF is legal and must be sent");
    m = tx.protect_frame(f);
    if (m.size() != 0) $fatal(1, "IV reuse: SA must stop after PN FFFFFFFF");
    $display("\nPN exhaustion OK: SA stopped, nothing sent in the clear");
    $finish;
  end
endmodule
