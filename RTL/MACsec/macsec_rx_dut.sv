// ============================================================================
// macsec_rx_dut.sv - Day 7 lab: behavioural MACsec RX block with planted bugs
//
// 64-bit AXI-Stream in and out, store-and-forward: a whole frame is collected,
// validated in one step, then the delivered frame (if any) is streamed out.
// Scope (kept small on purpose): one receive SC, AN 0..3, no XPN, no
// confidentiality offset, AES-128 or AES-256 chosen globally.
//
// +BUG=n turns on planted bug n (1..8). +BUG=0 or no plusarg is the clean DUT.
// The bugs are described on the course page behind a reveal button; read the
// symptoms first and hunt them with the bench.
//
// Configuration port (write only, only while no frame is in flight):
//   0x00        [1:0] validate frames (0 disabled, 1 check, 2 strict)
//               [2]   replay protect, [3] key size (0 = 128, 1 = 256)
//   0x01        replay window
//   0x02        SCI of the receive SC
//   0x10+4*an+w SAK word w of AN an (w=0 holds the first 8 key bytes)
//   0x20+an     install AN an: next PN = lowest PN = wdata, SA in use
//   0x24+an     retire AN an (SA not in use)
// ============================================================================
module macsec_rx_dut
  import macsec_pkg::*;
(
  input  logic        clk,
  input  logic        rst_n,
  // configuration
  input  logic        cfg_we,
  input  logic [7:0]  cfg_addr,
  input  logic [63:0] cfg_wdata,
  // AXI-Stream in: frame without FCS, byte 0 in tdata[7:0]
  input  logic        s_tvalid,
  output logic        s_tready,
  input  logic [63:0] s_tdata,
  input  logic [7:0]  s_tkeep,
  input  logic        s_tlast,
  // AXI-Stream out: frame for the Controlled Port
  output logic        m_tvalid,
  input  logic        m_tready,
  output logic [63:0] m_tdata,
  output logic [7:0]  m_tkeep,
  output logic        m_tlast,
  // one pulse per received frame: which counter it hit, delivered or not
  output logic        stat_valid,
  output logic [3:0]  stat_code,
  output logic        stat_deliver,
  output logic [31:0] cnt [12]
);
  int bug;
  initial if (!$value$plusargs("BUG=%d", bug)) bug = 0;

  // ---------------- configuration and SA state ----------------
  logic [1:0]   vf;
  logic         rp, key256;
  logic [31:0]  win;
  logic [63:0]  sci;
  logic [255:0] sak       [4];
  logic         in_use    [4];
  logic [63:0]  next_pn   [4];
  logic [63:0]  lowest_pn [4];

  // ---------------- frame buffers ----------------
  typedef enum logic [1:0] {S_RX, S_PROC, S_TX} st_e;
  st_e     st;
  bytes_t  rx_buf, tx_buf;
  int      tx_idx;
  rx_res_e p_res;                                // result of the frame in S_PROC
  bit      p_dlv;

  function automatic void push_byte(logic [7:0] b);
    bytes_t one = new[1];
    one[0] = b;
    rx_buf = cat(rx_buf, one);
  endfunction

  function automatic bytes_t key_of(int an);
    bytes_t k = new[key256 ? 32 : 16];
    foreach (k[i]) k[i] = sak[an][255-8*i -: 8];
    return k;
  endfunction

  // Only a frame that passed the ICV check may move these
  function automatic void update_pn(int an, logic [63:0] pn);
    if (pn >= next_pn[an]) next_pn[an] = pn + 1;
    if (next_pn[an] > 64'(win) && next_pn[an] - 64'(win) > lowest_pn[an])
      lowest_pn[an] = next_pn[an] - 64'(win);
  endfunction

  // The DUT has its own CTR datapath: data starts at counter 2
  function automatic bytes_t ctr_decrypt(bytes_t k, bit [95:0] iv, bytes_t d);
    bytes_t     r = new[d.size()];
    bit [127:0] ks;
    int         n = d.size();
    for (int blk = 0; 16*blk < n; blk++) begin
      ks = aes_enc(k, {iv, 32'(blk + 2)});
      for (int j = 0; j < 16 && 16*blk + j < n; j++) begin
        int idx = j;
        if (bug == 7 && n % 16 == 1 && 16*blk + j == n - 1) idx = 1;
        r[16*blk + j] = d[16*blk + j] ^ ks[127-8*idx -: 8];
      end
    end
    return r;
  endfunction

  // Validate one frame. Returns the counter index; dlv/out are what the
  // Controlled Port receives.
  function automatic rx_res_e process(bytes_t f, output bit dlv, output bytes_t out);
    bytes_t     none, sd, aad, ct, k;
    bit         v, es, sc, scb, e, c, strict, late, ok;
    bit [1:0]   an;
    int         sl, tlen, slen, off, sa_i;
    bit [63:0]  fsci, pn, low;
    bit [95:0]  iv;
    bit [127:0] icv_rx, icv_calc;

    dlv = 0; out = none; strict = (vf == 2);

    // 1. MACsec at all?
    if (f.size() < 14 || {f[12], f[13]} != ET_MACSEC) begin
      if (strict) return R_NOTAG;
      out = f; dlv = 1; return R_UNTAGGED;
    end

    // 2. SecTAG rules
    if (f.size() < 12+8+1+ICV_LEN) return R_BADTAG;
    {v, es, sc, scb, e, c, an} = f[14];
    sl   = f[15];
    tlen = sc ? 16 : 8;
    if (e && !c) return R_KAY;
    if ((v && bug != 6) || (sc && (es || scb)) || sl > 63) return R_BADTAG;
    if ({f[16], f[17], f[18], f[19]} == 0) return R_BADTAG;
    if (sl != 0 && bug != 3) begin
      slen = sl;
      if (f.size() < 12+tlen+sl+ICV_LEN) return R_BADTAG;
      if (f.size() > 12+tlen+sl+ICV_LEN && f.size() > 60) return R_BADTAG;
    end
    else begin
      slen = f.size() - 12 - tlen - ICV_LEN;
      if (slen < 0 || (sl == 0 && slen < 48)) return R_BADTAG;
    end

    // 3. SC and SA lookup
    if      (sc)  fsci = 64'(to_int(f, 20, 8));
    else if (es)  fsci = {48'(to_int(f, 6, 6)), 16'h0001};
    else if (scb) fsci = {48'(to_int(f, 6, 6)), 16'h0000};
    else          fsci = sci;
    sa_i = (bug == 8) ? int'(an[0]) : int'(an);
    sd   = slice(f, 12+tlen, slen);
    if (fsci != sci || !in_use[sa_i]) begin
      if (strict || c) return R_NOSAERR;
      out = cat(slice(f, 0, 12), sd); dlv = 1; return R_NOSA;
    end

    // 4. Replay pre-check
    low  = lowest_pn[sa_i];
    pn   = 64'(to_int(f, 16, 4));
    late = (bug == 2) ? (pn + 1 < low) : (pn < low);
    if (rp && late) return R_LATE;

    // 5. Decrypt and check the ICV
    k   = key_of(sa_i);
    off = e ? 0 : slen;
    aad = slice(f, 0, 12+tlen+off);
    ct  = slice(sd, off, slen-off);
    iv  = {fsci, pn[31:0]};
    out = cat(cat(slice(f, 0, 12), slice(sd, 0, off)), ctr_decrypt(k, iv, ct));
    if (vf == 0 && !c) begin
      dlv = 1; return late ? R_DELAYED : R_UNCHECKED;
    end
    if (bug == 1) update_pn(sa_i, pn);
    icv_rx   = to_int(f, 12+tlen+slen, ICV_LEN);
    icv_calc = gcm_tag(k, iv, aad, ct);
    ok = (bug == 4) ? (icv_rx[127:64] == icv_calc[127:64]) : (icv_rx == icv_calc);
    if (!ok) begin
      if (strict || (c && bug != 5)) begin out = none; return R_NOTVALID; end
      dlv = 1; return R_INVALID;
    end

    // 6. Success
    if (bug != 1) update_pn(sa_i, pn);
    dlv = 1;
    return late ? R_DELAYED : R_OK;
  endfunction

  // ---------------- configuration writes ----------------
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      vf <= 2; rp <= 1; key256 <= 0; win <= 0; sci <= 0;
      for (int i = 0; i < 4; i++) begin
        sak[i] <= '0; in_use[i] <= 0; next_pn[i] <= 1; lowest_pn[i] <= 1;
      end
    end
    else if (cfg_we) begin
      casez (cfg_addr)
        8'h00: {key256, rp, vf} <= cfg_wdata[3:0];
        8'h01: win <= cfg_wdata[31:0];
        8'h02: sci <= cfg_wdata;
        8'b0001_????: sak[cfg_addr[3:2]][255-64*cfg_addr[1:0] -: 64] <= cfg_wdata;
        8'h20, 8'h21, 8'h22, 8'h23: begin
          next_pn[cfg_addr[1:0]]   <= cfg_wdata;
          lowest_pn[cfg_addr[1:0]] <= cfg_wdata;
          in_use[cfg_addr[1:0]]    <= 1;
        end
        8'h24, 8'h25, 8'h26, 8'h27: in_use[cfg_addr[1:0]] <= 0;
        default: ;
      endcase
    end
  end

  // ---------------- receive, process, transmit ----------------
  assign s_tready = rst_n && (st == S_RX);

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      st <= S_RX; m_tvalid <= 0; m_tlast <= 0; m_tdata <= 0; m_tkeep <= 0;
      stat_valid <= 0; stat_code <= 0; stat_deliver <= 0;
      foreach (cnt[i]) cnt[i] <= 0;
      rx_buf = new[0];
    end
    else begin
      stat_valid <= 0;
      case (st)
        S_RX: if (s_tvalid) begin
          for (int b = 0; b < 8; b++)
            if (s_tkeep[b]) push_byte(s_tdata[8*b +: 8]);
          if (s_tlast) st <= S_PROC;
        end
        S_PROC: begin
          p_res  = process(rx_buf, p_dlv, tx_buf);
          rx_buf = new[0];
          cnt[int'(p_res)] <= cnt[int'(p_res)] + 1;
          stat_valid   <= 1;
          stat_code    <= 4'(int'(p_res));
          stat_deliver <= p_dlv;
          if (p_dlv && tx_buf.size() > 0) begin tx_idx = 0; st <= S_TX; load_beat(); end
          else st <= S_RX;
        end
        S_TX: if (m_tready) begin
          if (m_tlast) begin m_tvalid <= 0; m_tlast <= 0; st <= S_RX; end
          else begin tx_idx += 8; load_beat(); end
        end
        default: st <= S_RX;
      endcase
    end
  end

  // Put bytes tx_idx..tx_idx+7 of tx_buf on the output bus
  function automatic void load_beat();
    logic [63:0] d = 0;
    logic [7:0]  k = 0;
    for (int b = 0; b < 8; b++)
      if (tx_idx + b < tx_buf.size()) begin d[8*b +: 8] = tx_buf[tx_idx+b]; k[b] = 1; end
    m_tvalid <= 1; m_tdata <= d; m_tkeep <= k; m_tlast <= (tx_idx + 8 >= tx_buf.size());
  endfunction
endmodule
