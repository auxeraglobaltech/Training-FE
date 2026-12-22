// ============================================================================
// macsec_pkg.sv - golden reference code for the 7-day MACsec course
//
//   Day 1  crc32 / FCS, Ethernet frame class
//   Day 3  AES, GHASH, AES-GCM
//   Day 4  SecTAG build and parse, protect (TX)
//   Day 5  validate (RX) reference model with counters
//   Day 6  XPN packet-number recovery
//
// Everything is plain SystemVerilog, no DPI, so it runs in Xcelium as is.
// Byte order rule used everywhere: element [0] is the FIRST byte on the wire.
// ============================================================================
package macsec_pkg;

  typedef bit [7:0] u8;
  typedef u8        bytes_t[];

  localparam bit [15:0] ET_MACSEC = 16'h88E5;
  localparam int        ICV_LEN   = 16;

  // --------------------------------------------------------------------------
  // Small helpers
  // --------------------------------------------------------------------------
  function automatic int hexval(byte c);
    if (c >= "0" && c <= "9") return c - "0";
    if (c >= "a" && c <= "f") return c - "a" + 10;
    if (c >= "A" && c <= "F") return c - "A" + 10;
    return -1;                                   // spaces and separators
  endfunction

  // "88E5 2E00" -> '{88,E5,2E,00}
  function automatic bytes_t hex(string s);
    bytes_t r;
    int n = 0, hi = -1;
    r = new[s.len()/2 + 1];
    for (int i = 0; i < s.len(); i++) begin
      int v = hexval(s[i]);
      if (v < 0) continue;
      if (hi < 0) hi = v;
      else begin r[n] = u8'(hi*16 + v); n++; hi = -1; end
    end
    return slice(r, 0, n);
  endfunction

  function automatic string to_hex(bytes_t b);
    string s = "";
    foreach (b[i]) s = {s, $sformatf("%02x", b[i])};
    return s;
  endfunction

  function automatic bytes_t slice(bytes_t b, int from, int len);
    bytes_t r = new[len];
    for (int i = 0; i < len; i++) r[i] = b[from+i];
    return r;
  endfunction

  function automatic bytes_t cat(bytes_t a, bytes_t b);
    bytes_t r = new[a.size() + b.size()];
    foreach (a[i]) r[i] = a[i];
    foreach (b[i]) r[a.size()+i] = b[i];
    return r;
  endfunction

  function automatic bit same(bytes_t a, bytes_t b);
    if (a.size() != b.size()) return 0;
    foreach (a[i]) if (a[i] != b[i]) return 0;
    return 1;
  endfunction

  // Big-endian integer -> n bytes, most significant byte first (network order)
  function automatic bytes_t be(bit [127:0] v, int n);
    bytes_t r = new[n];
    for (int i = 0; i < n; i++) r[i] = u8'(v >> (8*(n-1-i)));
    return r;
  endfunction

  function automatic bit [127:0] to_int(bytes_t b, int from, int n);
    bit [127:0] v = 0;
    for (int i = 0; i < n; i++) v = {v[119:0], b[from+i]};
    return v;
  endfunction

  // --------------------------------------------------------------------------
  // Day 1: Ethernet FCS (CRC-32, reflected polynomial EDB88320)
  // --------------------------------------------------------------------------
  function automatic bit [31:0] crc32(bytes_t d);
    bit [31:0] c = '1;                           // preset to all ones
    foreach (d[i]) begin
      c ^= {24'h0, d[i]};                        // bit 0 of each byte goes first
      repeat (8) c = c[0] ? (c >> 1) ^ 32'hEDB88320 : (c >> 1);
    end
    return ~c;                                   // final complement
  endfunction

  // The FCS is sent least significant byte first with this CRC form
  function automatic bytes_t add_fcs(bytes_t f);
    bit [31:0] c = crc32(f);
    bytes_t t = new[4];
    for (int i = 0; i < 4; i++) t[i] = c[8*i +: 8];
    return cat(f, t);
  endfunction

  function automatic bit fcs_ok(bytes_t f);
    // Trick: CRC over (frame + good FCS) is always this constant
    return crc32(f) == 32'h2144DF1C;
  endfunction

  // Frame item. "err" is what a real sequence item needs: legal by default,
  // broken only on purpose.
  typedef enum {ETH_OK, ETH_BAD_FCS, ETH_RUNT, ETH_OVERSIZE} eth_err_e;

  class eth_frame;
    rand bit [47:0] da, sa;
    rand bit        has_vlan;
    rand bit [2:0]  pcp;
    rand bit [11:0] vid;
    rand bit [15:0] etype;
    rand int unsigned plen;                      // client payload length
    rand eth_err_e  err;
    bytes_t         payload;

    constraint c_legal { plen inside {[0:1500]};
                         etype inside {16'h0800, 16'h86DD, 16'h0806};
                         vid   inside {[1:4094]}; }
    // Weight the edges: that is where padding and tkeep bugs hide
    constraint c_edges { plen dist {[0:45]      := 1,
                                    46          := 40,
                                    47          := 40,
                                    [48:1498]   :/ 200,
                                    1499        := 40,
                                    1500        := 40}; }
    constraint c_err   { err dist {ETH_OK := 90, ETH_BAD_FCS := 5,
                                   ETH_RUNT := 3, ETH_OVERSIZE := 2}; }

    function void post_randomize();
      payload = new[plen];
      foreach (payload[i]) payload[i] = u8'($urandom);
    endfunction

    // DA..payload, padded to 60 bytes (64 with FCS), no FCS yet
    function bytes_t pack(bit pad = 1);
      bytes_t f, z;
      f = cat(be(128'(da), 6), be(128'(sa), 6));
      if (has_vlan) f = cat(f, be({96'h0, 16'h8100, pcp, 1'b0, vid}, 4));
      f = cat(f, be(128'(etype), 2));
      f = cat(f, payload);
      if (pad && f.size() < 60) begin
        z = new[60 - f.size()];
        f = cat(f, z);
      end
      return f;
    endfunction

    // What goes on the wire, including the chosen error
    function bytes_t wire_bytes();
      bytes_t f = pack(err != ETH_RUNT), z;
      if (err == ETH_RUNT)     f = slice(f, 0, 40);
      if (err == ETH_OVERSIZE) begin z = new[1600]; f = cat(f, z); end
      f = add_fcs(f);
      if (err == ETH_BAD_FCS)  f[f.size()-1] ^= 8'h01;
      return f;
    endfunction
  endclass

  // --------------------------------------------------------------------------
  // Day 3: AES block encrypt (128 and 256). GCM never needs AES decrypt.
  // --------------------------------------------------------------------------
  localparam bit [7:0] SBOX [256] = '{
    8'h63,8'h7c,8'h77,8'h7b,8'hf2,8'h6b,8'h6f,8'hc5,8'h30,8'h01,8'h67,8'h2b,8'hfe,8'hd7,8'hab,8'h76,
    8'hca,8'h82,8'hc9,8'h7d,8'hfa,8'h59,8'h47,8'hf0,8'had,8'hd4,8'ha2,8'haf,8'h9c,8'ha4,8'h72,8'hc0,
    8'hb7,8'hfd,8'h93,8'h26,8'h36,8'h3f,8'hf7,8'hcc,8'h34,8'ha5,8'he5,8'hf1,8'h71,8'hd8,8'h31,8'h15,
    8'h04,8'hc7,8'h23,8'hc3,8'h18,8'h96,8'h05,8'h9a,8'h07,8'h12,8'h80,8'he2,8'heb,8'h27,8'hb2,8'h75,
    8'h09,8'h83,8'h2c,8'h1a,8'h1b,8'h6e,8'h5a,8'ha0,8'h52,8'h3b,8'hd6,8'hb3,8'h29,8'he3,8'h2f,8'h84,
    8'h53,8'hd1,8'h00,8'hed,8'h20,8'hfc,8'hb1,8'h5b,8'h6a,8'hcb,8'hbe,8'h39,8'h4a,8'h4c,8'h58,8'hcf,
    8'hd0,8'hef,8'haa,8'hfb,8'h43,8'h4d,8'h33,8'h85,8'h45,8'hf9,8'h02,8'h7f,8'h50,8'h3c,8'h9f,8'ha8,
    8'h51,8'ha3,8'h40,8'h8f,8'h92,8'h9d,8'h38,8'hf5,8'hbc,8'hb6,8'hda,8'h21,8'h10,8'hff,8'hf3,8'hd2,
    8'hcd,8'h0c,8'h13,8'hec,8'h5f,8'h97,8'h44,8'h17,8'hc4,8'ha7,8'h7e,8'h3d,8'h64,8'h5d,8'h19,8'h73,
    8'h60,8'h81,8'h4f,8'hdc,8'h22,8'h2a,8'h90,8'h88,8'h46,8'hee,8'hb8,8'h14,8'hde,8'h5e,8'h0b,8'hdb,
    8'he0,8'h32,8'h3a,8'h0a,8'h49,8'h06,8'h24,8'h5c,8'hc2,8'hd3,8'hac,8'h62,8'h91,8'h95,8'he4,8'h79,
    8'he7,8'hc8,8'h37,8'h6d,8'h8d,8'hd5,8'h4e,8'ha9,8'h6c,8'h56,8'hf4,8'hea,8'h65,8'h7a,8'hae,8'h08,
    8'hba,8'h78,8'h25,8'h2e,8'h1c,8'ha6,8'hb4,8'hc6,8'he8,8'hdd,8'h74,8'h1f,8'h4b,8'hbd,8'h8b,8'h8a,
    8'h70,8'h3e,8'hb5,8'h66,8'h48,8'h03,8'hf6,8'h0e,8'h61,8'h35,8'h57,8'hb9,8'h86,8'hc1,8'h1d,8'h9e,
    8'he1,8'hf8,8'h98,8'h11,8'h69,8'hd9,8'h8e,8'h94,8'h9b,8'h1e,8'h87,8'he9,8'hce,8'h55,8'h28,8'hdf,
    8'h8c,8'ha1,8'h89,8'h0d,8'hbf,8'he6,8'h42,8'h68,8'h41,8'h99,8'h2d,8'h0f,8'hb0,8'h54,8'hbb,8'h16  };

  function automatic bit [7:0] xt(bit [7:0] b);          // multiply by x
    return b[7] ? (b << 1) ^ 8'h1b : (b << 1);
  endfunction

  function automatic bit [31:0] subw(bit [31:0] w);
    return {SBOX[w[31:24]], SBOX[w[23:16]], SBOX[w[15:8]], SBOX[w[7:0]]};
  endfunction

  function automatic bit [127:0] aes_enc(bytes_t key, bit [127:0] blk);
    int        nk = key.size()/4;                // 4 or 8 words
    int        nr = nk + 6;                      // 10 or 14 rounds
    bit [31:0] w [60];
    bit [31:0] t;
    bit [7:0]  rc = 8'h01;
    bit [7:0]  s [16], n [16];
    bit [127:0] o;

    for (int i = 0; i < nk; i++) w[i] = 32'(to_int(key, 4*i, 4));
    for (int i = nk; i < 4*(nr+1); i++) begin
      t = w[i-1];
      if (i % nk == 0) begin
        t  = subw({t[23:0], t[31:24]}) ^ {rc, 24'h0};
        rc = xt(rc);
      end
      else if (nk == 8 && i % nk == 4) t = subw(t);
      w[i] = w[i-nk] ^ t;
    end

    for (int i = 0; i < 16; i++) s[i] = blk[127-8*i -: 8] ^ w[i/4][31-8*(i%4) -: 8];
    for (int r = 1; r <= nr; r++) begin
      for (int c = 0; c < 4; c++)                // SubBytes + ShiftRows
        for (int k = 0; k < 4; k++) n[4*c+k] = SBOX[s[4*((c+k)%4)+k]];
      for (int c = 0; c < 4; c++) begin          // MixColumns, not in last round
        bit [7:0] a0 = n[4*c], a1 = n[4*c+1], a2 = n[4*c+2], a3 = n[4*c+3];
        if (r != nr) begin
          n[4*c]   = xt(a0) ^ xt(a1) ^ a1 ^ a2 ^ a3;
          n[4*c+1] = a0 ^ xt(a1) ^ xt(a2) ^ a2 ^ a3;
          n[4*c+2] = a0 ^ a1 ^ xt(a2) ^ xt(a3) ^ a3;
          n[4*c+3] = xt(a0) ^ a0 ^ a1 ^ a2 ^ xt(a3);
        end
      end
      for (int i = 0; i < 16; i++) s[i] = n[i] ^ w[4*r + i/4][31-8*(i%4) -: 8];
    end
    for (int i = 0; i < 16; i++) o[127-8*i -: 8] = s[i];
    return o;
  endfunction

  // --------------------------------------------------------------------------
  // Day 3: GHASH and GCM
  // GCM bit order is "backwards": bit [127] here is the coefficient of x^0.
  // That is why the shift goes right and the reduction constant is E1 at the top.
  // --------------------------------------------------------------------------
  function automatic bit [127:0] gf_mult(bit [127:0] x, bit [127:0] y);
    bit [127:0] z = 0, v = y;
    for (int i = 127; i >= 0; i--) begin
      if (x[i]) z ^= v;
      v = v[0] ? (v >> 1) ^ {8'hE1, 120'h0} : (v >> 1);
    end
    return z;
  endfunction

  function automatic bit [127:0] ghash_upd(bit [127:0] h, bit [127:0] y, bytes_t d);
    // Absorb d, zero-padding the last block to 16 bytes
    for (int i = 0; i < d.size(); i += 16) begin
      bit [127:0] b = 0;
      for (int k = 0; k < 16; k++)
        if (i+k < d.size()) b[127-8*k -: 8] = d[i+k];
      y = gf_mult(y ^ b, h);
    end
    return y;
  endfunction

  function automatic bit [127:0] gcm_tag(bytes_t key, bit [95:0] iv,
                                         bytes_t aad, bytes_t ct);
    bit [127:0] h, y;
    h = aes_enc(key, 128'h0);                    // hash subkey
    y = ghash_upd(h, 128'h0, aad);
    y = ghash_upd(h, y, ct);
    y = gf_mult(y ^ {64'(aad.size()*8), 64'(ct.size()*8)}, h);
    return y ^ aes_enc(key, {iv, 32'd1});        // J0 = IV || 1
  endfunction

  // CTR part. Same function encrypts and decrypts. Data starts at counter 2.
  function automatic bytes_t gcm_ctr(bytes_t key, bit [95:0] iv, bytes_t d);
    bytes_t r = new[d.size()];
    bit [127:0] ks;
    bit [31:0]  ctr = 32'd2;
    foreach (d[i]) begin
      if (i % 16 == 0) begin ks = aes_enc(key, {iv, ctr}); ctr++; end
      r[i] = d[i] ^ ks[127-8*(i%16) -: 8];
    end
    return r;
  endfunction

  // --------------------------------------------------------------------------
  // Day 4: SecTAG and the protect function
  // --------------------------------------------------------------------------
  typedef struct packed {
    bit v;                                       // version, must be 0
    bit es;                                      // end station
    bit sc;                                      // SCI is present
    bit scb;                                     // single copy broadcast
    bit e;                                       // encrypted
    bit c;                                       // changed text
    bit [1:0] an;                                // association number
  } tci_an_t;

  class macsec_sa;
    bit         in_use;
    bytes_t     sak;
    bit [63:0]  next_pn   = 1;
    bit [63:0]  lowest_pn = 1;                   // RX only
    bit [31:0]  ssci;                            // XPN only
    bit [95:0]  salt;                            // XPN only
    function void set_key(bytes_t k, bit [63:0] pn = 1);
      sak = k; next_pn = pn; lowest_pn = pn; in_use = 1;
    endfunction
  endclass

  function automatic bit [95:0] make_iv(bit xpn, bit [63:0] sci, macsec_sa sa,
                                        bit [63:0] pn);
    return xpn ? {sa.ssci, pn} ^ sa.salt : {sci, pn[31:0]};
  endfunction

  class macsec_tx_model;
    bit [63:0] sci;
    bit        protect    = 1;
    bit        encrypt    = 1;
    bit        include_sci= 1;
    bit        end_station= 0;
    bit        scb        = 0;
    bit        xpn        = 0;
    int        conf_offset= 0;                   // 0, 30 or 50
    bit [1:0]  an         = 0;
    macsec_sa  sa [4];
    longint unsigned OutPktsUntagged, OutPktsProtected, OutPktsEncrypted;

    function new(); foreach (sa[i]) sa[i] = new(); endfunction

    // f = DA | SA | user data (EtherType onwards), no FCS.
    // Returns an empty array when the frame must be discarded.
    function bytes_t protect_frame(bytes_t f);
      bytes_t  hdr, tag, ud, aad, clr, pt, ct, out, none;
      tci_an_t tci;
      macsec_sa s = sa[an];
      bit [63:0] pn;
      bit [95:0] iv;
      int      off;

      if (!protect) begin OutPktsUntagged++; return f; end
      if (!s.in_use) return none;                // no key, never send in clear

      pn  = s.next_pn;
      hdr = slice(f, 0, 12);
      ud  = slice(f, 12, f.size()-12);

      tci = '{v:0, es:end_station & !include_sci, sc:include_sci,
              scb:scb & !include_sci, e:encrypt, c:encrypt, an:an};
      tag = cat(be(128'(ET_MACSEC), 2), be(128'(tci), 1));
      tag = cat(tag, be(ud.size() < 48 ? 128'(ud.size()) : 128'd0, 1));   // SL
      tag = cat(tag, be(128'(pn[31:0]), 4));
      if (include_sci) tag = cat(tag, be(128'(sci), 8));

      off = !encrypt ? ud.size() :
            (conf_offset < ud.size()) ? conf_offset : ud.size();
      clr = slice(ud, 0, off);                   // authenticated only
      pt  = slice(ud, off, ud.size()-off);       // encrypted + authenticated
      iv  = make_iv(xpn, sci, s, pn);
      ct  = gcm_ctr(s.sak, iv, pt);
      aad = cat(cat(hdr, tag), clr);
      out = cat(cat(aad, ct), be(gcm_tag(s.sak, iv, aad, ct), 16));

      // PN 2^32-1 (or 2^64-1) may be used once. Then the SA must stop.
      if (pn == (xpn ? 64'hFFFF_FFFF_FFFF_FFFF : 64'hFFFF_FFFF)) s.in_use = 0;
      else s.next_pn = pn + 1;
      if (encrypt) OutPktsEncrypted++; else OutPktsProtected++;
      return out;
    endfunction
  endclass

  // --------------------------------------------------------------------------
  // Day 6: XPN. Only 32 bits travel in the SecTAG, RX rebuilds the top half.
  // --------------------------------------------------------------------------
  function automatic bit [63:0] xpn_recover(bit [63:0] lowest_pn, bit [31:0] rx);
    bit [31:0] up = lowest_pn[63:32];
    if (lowest_pn[31] && !rx[31]) up++;          // lower half has rolled over
    return {up, rx};
  endfunction

  // --------------------------------------------------------------------------
  // Day 5: RX reference model
  // --------------------------------------------------------------------------
  typedef enum {VF_DISABLED, VF_CHECK, VF_STRICT} vf_e;

  // One value per frame: which counter it must hit
  typedef enum {R_UNTAGGED, R_NOTAG, R_BADTAG, R_KAY, R_NOSA, R_NOSAERR,
                R_LATE, R_NOTVALID, R_INVALID, R_UNCHECKED, R_DELAYED, R_OK} rx_res_e;

  class macsec_rx_model;
    vf_e         vf             = VF_STRICT;
    bit          replay_protect = 1;
    bit [31:0]   replay_window  = 0;
    bit          xpn            = 0;
    int          conf_offset    = 0;
    bit [63:0]   sci;                            // one receive SC in this model
    macsec_sa    sa [4];
    int unsigned cnt [12];                       // indexed by rx_res_e

    function new(); foreach (sa[i]) sa[i] = new(); endfunction

    // f = frame without FCS. deliver=1 means "goes to the Controlled Port".
    function rx_res_e validate(bytes_t f, output bit deliver, output bytes_t out);
      rx_res_e r = check(f, deliver, out);
      cnt[int'(r)]++;
      return r;
    endfunction

    local function rx_res_e check(bytes_t f, output bit deliver, output bytes_t out);
      tci_an_t   tci;
      bytes_t    none, aad, sd, ct;
      bit [63:0] fsci, pn, low;
      bit [95:0] iv;
      bit        ok, strict, late;
      int        tlen, sl, slen, off;
      macsec_sa  s;

      out = none; deliver = 0; strict = (vf == VF_STRICT);

      // 1. Is it a MACsec frame at all?
      if (f.size() < 14 || to_int(f, 12, 2) != 128'(ET_MACSEC)) begin
        if (strict) return R_NOTAG;
        out = f; deliver = 1; return R_UNTAGGED;
      end

      // 2. SecTAG rules. A bad tag is dropped in every mode.
      if (f.size() < 12+8+1+ICV_LEN) return R_BADTAG;
      tci  = tci_an_t'(f[14]);
      sl   = int'(f[15]);
      tlen = tci.sc ? 16 : 8;
      if (tci.e && !tci.c) return R_KAY;         // reserved for the KaY
      if (tci.v || (tci.sc && (tci.es || tci.scb)) || sl > 63) return R_BADTAG;
      if (!xpn && to_int(f, 16, 4) == 0) return R_BADTAG;
      if (sl != 0) begin
        slen = sl;
        if (f.size() < 12+tlen+sl+ICV_LEN) return R_BADTAG;
        // Extra bytes are tolerated only if they are MAC padding up to 60
        if (f.size() > 12+tlen+sl+ICV_LEN && f.size() > 60) return R_BADTAG;
      end
      else begin
        slen = f.size() - 12 - tlen - ICV_LEN;
        if (slen < 48) return R_BADTAG;
      end

      // 3. Which SC and SA?
      if      (tci.sc)  fsci = 64'(to_int(f, 20, 8));
      else if (tci.es)  fsci = {48'(to_int(f, 6, 6)), 16'h0001};
      else if (tci.scb) fsci = {48'(to_int(f, 6, 6)), 16'h0000};
      else              fsci = sci;              // point to point: only one SC
      s  = sa[tci.an];
      sd = slice(f, 12+tlen, slen);
      if (fsci != sci || !s.in_use) begin
        if (strict || tci.c) return R_NOSAERR;
        out = cat(slice(f, 0, 12), sd); deliver = 1; return R_NOSA;
      end

      // 4. Replay check, first pass (before spending time on crypto)
      low  = s.lowest_pn;
      pn   = xpn ? xpn_recover(low, 32'(to_int(f, 16, 4))) : 64'(to_int(f, 16, 4));
      late = (pn < low);
      if (replay_protect && late) return R_LATE;

      // 5. Crypto
      off = !tci.e ? slen : (conf_offset < slen) ? conf_offset : slen;
      aad = slice(f, 0, 12+tlen+off);
      ct  = slice(sd, off, slen-off);
      iv  = make_iv(xpn, fsci, s, pn);
      out = cat(cat(slice(f, 0, 12), slice(sd, 0, off)), gcm_ctr(s.sak, iv, ct));
      if (vf == VF_DISABLED && !tci.c) begin     // no validation at all
        deliver = 1;
        return late ? R_DELAYED : R_UNCHECKED;
      end
      ok = gcm_tag(s.sak, iv, aad, ct) == to_int(f, 12+tlen+slen, ICV_LEN);

      if (!ok) begin                             // NOTE: no PN update here
        if (strict || tci.c) begin out = none; return R_NOTVALID; end
        deliver = 1; return R_INVALID;
      end

      // 6. Only a frame that passed the ICV check may move the PN state
      if (pn >= s.next_pn) s.next_pn = pn + 1;
      if (s.next_pn > 64'(replay_window) &&
          s.next_pn - 64'(replay_window) > s.lowest_pn)
        s.lowest_pn = s.next_pn - 64'(replay_window);
      deliver = 1;
      return late ? R_DELAYED : R_OK;
    endfunction
  endclass

endpackage
