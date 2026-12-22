// Cross-check macsec_pkg::gcm_ctr and gcm_tag against an independent library.
// The vectors come from Python 'cryptography' (OpenSSL): see gen_gcm_vectors.py.
// AES-128 and AES-256, AAD and data lengths 0..31, so every length mod 16 is hit.
// xrun -sv ../macsec_pkg.sv gcm_xcheck.sv
module gcm_xcheck;
  import macsec_pkg::*;
  int n, fails;

  task automatic vec(string key, string iv, string aad, string pt, string ct, string tag);
    bytes_t     k = hex(key), a = hex(aad), p = hex(pt), c;
    bit [95:0]  v = 96'(to_int(hex(iv), 0, 12));
    bit [127:0] t;
    c = gcm_ctr(k, v, p);
    t = gcm_tag(k, v, a, c);
    n++;
    if (!same(c, hex(ct)) || t != to_int(hex(tag), 0, 16)) begin
      fails++;
      if (fails <= 5)
        $display("FAIL key=%0d bits aad=%0d data=%0d\n  ct  got %s exp %s\n  tag got %032x exp %s",
                 k.size()*8, a.size(), p.size(), to_hex(c), ct, t, tag);
    end
    // Decrypt direction: the same CTR function must give the plaintext back
    if (!same(gcm_ctr(k, v, c), p)) begin
      fails++;
      $display("FAIL decrypt round trip, aad=%0d data=%0d", a.size(), p.size());
    end
  endtask

  initial begin
    `include "gcm_xcheck_vec.svh"
    $display("%0d vectors checked against Python cryptography, %0d failure(s)", n, fails);
    if (fails || n != 2048) $fatal(1, "gcm cross-check failed");
    $finish;
  end
endmodule
