// ============================================================================
// macsec_uvm_pkg.sv - Day 7 lab: compact UVM bench for macsec_rx_dut
//
//   rx_if          pins of the DUT, one clocking block for every reader
//   mx_cfg         one configuration, applied to the DUT and the model alike
//   mx_driver      AXI-Stream source + configuration writes
//   mx_monitor     accepted input frames, delivered output frames, status
//   mx_scoreboard  macsec_rx_model is the reference: counter, deliver, data
//   mx_good_seq    legal traffic on every installed AN, all length classes
//   mx_err_seq     one frame per error class, plus replay and PN tricks
//   mx_full_test   strict / check / disabled phases, each good + error traffic
//
// Timing rule (the lesson of lab 2): everything the bench writes changes #1
// after the clock edge, everything it reads is sampled through mon_cb.
// ============================================================================
interface rx_if (input logic clk, input logic rst_n);
  logic        cfg_we = 0;
  logic [7:0]  cfg_addr = 0;
  logic [63:0] cfg_wdata = 0;
  logic        s_tvalid = 0, s_tlast = 0, s_tready;
  logic [63:0] s_tdata = 0;
  logic [7:0]  s_tkeep = 0;
  logic        m_tvalid, m_tlast, m_tready = 0;
  logic [63:0] m_tdata;
  logic [7:0]  m_tkeep;
  logic        stat_valid, stat_deliver;
  logic [3:0]  stat_code;
  logic [31:0] cnt [12];

  clocking mon_cb @(posedge clk);
    default input #1step;
    input s_tvalid, s_tready, s_tdata, s_tkeep, s_tlast;
    input m_tvalid, m_tready, m_tdata, m_tkeep, m_tlast;
    input stat_valid, stat_code, stat_deliver;
  endclocking

  // The DUT's output must obey the same stream rules as lab 2
  a_m_hold: assert property (@(posedge clk) disable iff (!rst_n)
    m_tvalid && !m_tready |=> m_tvalid && $stable(m_tdata) && $stable(m_tkeep) && $stable(m_tlast));
  a_m_keep: assert property (@(posedge clk) disable iff (!rst_n)
    m_tvalid && !m_tlast |-> m_tkeep == 8'hFF);
endinterface

package macsec_uvm_pkg;
  import uvm_pkg::*;
  `include "uvm_macros.svh"
  import macsec_pkg::*;

  // --------------------------------------------------------------------------
  // Configuration: what the test programs into the DUT and the model
  // --------------------------------------------------------------------------
  class mx_cfg extends uvm_object;
    `uvm_object_utils(mx_cfg)
    vf_e        vf      = VF_STRICT;
    bit         rp      = 1;
    bit [31:0]  win     = 0;
    bit         key256  = 0;
    bit [63:0]  sci     = 64'h0011_2233_4455_0001;
    bit         in_use  [4];
    bytes_t     key     [4];
    bit [63:0]  init_pn [4];
    macsec_tx_model tx;                          // the peer that builds frames

    function new(string name = "mx_cfg"); super.new(name); endfunction

    // Fresh keys for every AN; the TX peer gets the same SAs
    function void make(vf_e v, bit r, int w, bit k256, bit [3:0] ans);
      vf = v; rp = r; win = 32'(w); key256 = k256;
      tx = new(); tx.sci = sci;
      foreach (key[i]) begin
        key[i] = new[k256 ? 32 : 16];
        foreach (key[i][j]) key[i][j] = u8'($urandom);
        in_use[i]  = ans[i];
        init_pn[i] = 64'($urandom_range(1, 1000));
        if (in_use[i]) tx.sa[i].set_key(key[i], init_pn[i]);
      end
    endfunction
  endclass

  class mx_item extends uvm_sequence_item;
    `uvm_object_utils(mx_item)
    bytes_t frame;
    string  what = "";
    function new(string name = "mx_item"); super.new(name); endfunction
    function string convert2string();
      return $sformatf("%s (%0d bytes)", what, frame.size());
    endfunction
  endclass

  class mx_stat extends uvm_object;
    `uvm_object_utils(mx_stat)
    rx_res_e code;
    bit      dlv;
    function new(string name = "mx_stat"); super.new(name); endfunction
  endclass

  // --------------------------------------------------------------------------
  // Driver
  // --------------------------------------------------------------------------
  class mx_driver extends uvm_driver #(mx_item);
    `uvm_component_utils(mx_driver)
    virtual rx_if vif;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction

    function void build_phase(uvm_phase phase);
      if (!uvm_config_db #(virtual rx_if)::get(this, "", "vif", vif))
        `uvm_fatal("NOVIF", "rx_if not set")
    endfunction

    task run_phase(uvm_phase phase);
      forever begin
        seq_item_port.get_next_item(req);
        drive(req.frame);
        seq_item_port.item_done();
      end
    endtask

    // Byte 0 in tdata[7:0]; the bus changes #1 after an edge
    task drive(bytes_t f);
      @(vif.mon_cb);
      for (int i = 0; i < f.size(); i += 8) begin
        logic [63:0] d = 0;
        logic [7:0]  k = 0;
        for (int b = 0; b < 8; b++)
          if (i + b < f.size()) begin d[8*b +: 8] = f[i+b]; k[b] = 1; end
        #1 vif.s_tvalid = 1; vif.s_tdata = d; vif.s_tkeep = k; vif.s_tlast = (i + 8 >= f.size());
        do @(vif.mon_cb); while (!vif.mon_cb.s_tready);
      end
      #1 vif.s_tvalid = 0; vif.s_tlast = 0;
    endtask

    task write_cfg(bit [7:0] a, bit [63:0] d);
      @(vif.mon_cb);
      #1 vif.cfg_we = 1; vif.cfg_addr = a; vif.cfg_wdata = d;
      @(vif.mon_cb);
      #1 vif.cfg_we = 0;
    endtask

    // Program one whole configuration (only while the DUT is idle)
    task apply(mx_cfg c);
      write_cfg(8'h00, {60'h0, c.key256, c.rp, 2'(c.vf)});
      write_cfg(8'h01, 64'(c.win));
      write_cfg(8'h02, c.sci);
      for (int an = 0; an < 4; an++) begin
        bit [255:0] k = 0;
        foreach (c.key[an][j]) k[255-8*j -: 8] = c.key[an][j];
        for (int w = 0; w < 4; w++) write_cfg(8'(8'h10 + 4*an + w), k[255-64*w -: 64]);
        if (c.in_use[an]) write_cfg(8'(8'h20 + an), c.init_pn[an]);
        else              write_cfg(8'(8'h24 + an), 0);
      end
    endtask
  endclass

  // --------------------------------------------------------------------------
  // Monitor: three streams, all sampled through mon_cb
  // --------------------------------------------------------------------------
  class mx_monitor extends uvm_monitor;
    `uvm_component_utils(mx_monitor)
    virtual rx_if vif;
    uvm_analysis_port #(mx_item) in_ap, out_ap;
    uvm_analysis_port #(mx_stat) stat_ap;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction

    function void build_phase(uvm_phase phase);
      in_ap = new("in_ap", this); out_ap = new("out_ap", this); stat_ap = new("stat_ap", this);
      if (!uvm_config_db #(virtual rx_if)::get(this, "", "vif", vif))
        `uvm_fatal("NOVIF", "rx_if not set")
    endfunction

    task run_phase(uvm_phase phase);
      bytes_t in_cur, out_cur, one = new[1];
      forever begin
        @(vif.mon_cb);
        if (vif.mon_cb.s_tvalid && vif.mon_cb.s_tready) begin
          for (int b = 0; b < 8; b++)
            if (vif.mon_cb.s_tkeep[b]) begin one[0] = vif.mon_cb.s_tdata[8*b +: 8]; in_cur = cat(in_cur, one); end
          if (vif.mon_cb.s_tlast) begin
            mx_item t = mx_item::type_id::create("in");
            t.frame = in_cur; in_cur = new[0];
            in_ap.write(t);
          end
        end
        if (vif.mon_cb.stat_valid) begin
          mx_stat s = mx_stat::type_id::create("stat");
          s.code = rx_res_e'(vif.mon_cb.stat_code); s.dlv = vif.mon_cb.stat_deliver;
          stat_ap.write(s);
        end
        if (vif.mon_cb.m_tvalid && vif.mon_cb.m_tready) begin
          for (int b = 0; b < 8; b++)
            if (vif.mon_cb.m_tkeep[b]) begin one[0] = vif.mon_cb.m_tdata[8*b +: 8]; out_cur = cat(out_cur, one); end
          if (vif.mon_cb.m_tlast) begin
            mx_item t = mx_item::type_id::create("out");
            t.frame = out_cur; out_cur = new[0];
            out_ap.write(t);
          end
        end
      end
    endtask
  endclass

  class mx_agent extends uvm_agent;
    `uvm_component_utils(mx_agent)
    mx_driver                  drv;
    uvm_sequencer #(mx_item)   sqr;
    mx_monitor                 mon;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      drv = mx_driver::type_id::create("drv", this);
      sqr = uvm_sequencer #(mx_item)::type_id::create("sqr", this);
      mon = mx_monitor::type_id::create("mon", this);
    endfunction
    function void connect_phase(uvm_phase phase);
      drv.seq_item_port.connect(sqr.seq_item_export);
    endfunction
  endclass

  // --------------------------------------------------------------------------
  // Scoreboard and coverage
  // --------------------------------------------------------------------------
  `uvm_analysis_imp_decl(_in)
  `uvm_analysis_imp_decl(_out)
  `uvm_analysis_imp_decl(_stat)

  class mx_scoreboard extends uvm_component;
    `uvm_component_utils(mx_scoreboard)
    uvm_analysis_imp_in   #(mx_item, mx_scoreboard) in_imp;
    uvm_analysis_imp_out  #(mx_item, mx_scoreboard) out_imp;
    uvm_analysis_imp_stat #(mx_stat, mx_scoreboard) stat_imp;
    virtual rx_if   vif;
    macsec_rx_model model;

    // What the model expects, in frame order
    rx_res_e exp_code [$];
    bit      exp_dlv  [$];
    bytes_t  exp_data [$];
    bytes_t  out_q    [$];                       // delivered data still to arrive
    bit      out_skip [$];                       // 1 = DUT delivered, model did not
    int      n_in, n_bad;

    // Sampled once per received frame
    vf_e     c_vf;
    rx_res_e c_res;
    bit      c_tag, c_c, c_short;
    bit [1:0] c_an;
    int      c_lmod;
    covergroup cg;
      cp_res:   coverpoint c_res;
      cp_vf:    coverpoint c_vf;
      cp_c:     coverpoint c_c iff (c_tag);
      cp_an:    coverpoint c_an iff (c_tag);
      cp_lmod:  coverpoint c_lmod iff (c_tag) { bins m[] = {[0:15]}; }
      cp_short: coverpoint c_short iff (c_tag);
      x_vf_c_res: cross cp_vf, cp_c, cp_res;     // the RX decision table
      x_an_res:   cross cp_an, cp_res;           // every AN reaches every outcome
      x_c_lmod:   cross cp_c, cp_lmod;           // partial last block, both modes
    endgroup

    function new(string name, uvm_component parent);
      super.new(name, parent);
      cg = new();
    endfunction

    function void build_phase(uvm_phase phase);
      in_imp = new("in_imp", this); out_imp = new("out_imp", this); stat_imp = new("stat_imp", this);
      model = new();
      if (!uvm_config_db #(virtual rx_if)::get(this, "", "vif", vif))
        `uvm_fatal("NOVIF", "rx_if not set")
    endfunction

    // Same configuration as the DUT. Counters are NOT cleared, like the DUT.
    function void apply(mx_cfg c);
      model.vf = c.vf; model.replay_protect = c.rp; model.replay_window = c.win;
      model.sci = c.sci; model.xpn = 0; model.conf_offset = 0;
      foreach (model.sa[i]) begin
        if (c.in_use[i]) model.sa[i].set_key(c.key[i], c.init_pn[i]);
        else             model.sa[i].in_use = 0;
      end
    endfunction

    // Plain helpers: a ?: between string literals of different length pads them
    function string dd(bit d);
      if (d) return "deliver";
      return "drop";
    endfunction
    function string cname(int i);
      rx_res_e e = rx_res_e'(i);
      return e.name();
    endfunction

    function bit idle();
      return exp_code.size() == 0 && out_q.size() == 0;
    endfunction

    function void write_in(mx_item t);
      bit d; bytes_t o; rx_res_e r;
      bytes_t f = t.frame;
      r = model.validate(f, d, o);
      exp_code.push_back(r); exp_dlv.push_back(d); exp_data.push_back(o);
      n_in++;
      // coverage
      c_vf = model.vf; c_res = r;
      c_tag = f.size() >= 36 && to_int(f, 12, 2) == 128'(ET_MACSEC);
      if (c_tag) begin
        int tl = f[14][5] ? 16 : 8;
        int sl = f[15];
        c_c = f[14][2]; c_an = f[14][1:0]; c_short = (sl != 0);
        c_lmod = (sl != 0) ? sl % 16 : (f.size() - 12 - tl - 16) % 16;
        if (c_lmod < 0) c_lmod = 0;
      end
      cg.sample();
    endfunction

    function void write_stat(mx_stat s);
      rx_res_e r; bit d; bytes_t o;
      if (exp_code.size() == 0) begin
        `uvm_error("SB", $sformatf("status %s with no frame expected", s.code.name()))
        n_bad++; return;
      end
      r = exp_code.pop_front(); d = exp_dlv.pop_front(); o = exp_data.pop_front();
      if (s.code != r || s.dlv != d) begin
        `uvm_error("SB", $sformatf("counter/deliver mismatch: DUT %s/%s, model %s/%s",
                   s.code.name(), dd(s.dlv), r.name(), dd(d)))
        n_bad++;
      end
      // Line up the output stream with what the DUT will actually send
      if (s.dlv && d) begin out_q.push_back(o); out_skip.push_back(0); end
      else if (s.dlv)  begin out_q.push_back(o); out_skip.push_back(1); end
    endfunction

    function void write_out(mx_item t);
      bytes_t e; bit skip;
      if (out_q.size() == 0) begin
        `uvm_error("SB", "delivered frame with nothing expected"); n_bad++; return;
      end
      e = out_q.pop_front(); skip = out_skip.pop_front();
      if (!skip && !same(t.frame, e)) begin
        int i = 0;
        while (i < t.frame.size() && i < e.size() && t.frame[i] == e[i]) i++;
        `uvm_error("SB", $sformatf("delivered data mismatch (%0d bytes, model %0d), first difference at byte %0d",
                   t.frame.size(), e.size(), i))
        n_bad++;
      end
    endfunction

    function void check_phase(uvm_phase phase);
      if (!idle()) `uvm_error("SB", $sformatf("%0d frame(s) never finished", exp_code.size()))
      foreach (model.cnt[i])
        if (vif.cnt[i] != model.cnt[i])
          `uvm_error("SB", $sformatf("counter %s: DUT %0d, model %0d",
                     cname(i), vif.cnt[i], model.cnt[i]))
    endfunction

    function void report_phase(uvm_phase phase);
      string s = "";
      foreach (model.cnt[i]) s = {s, $sformatf("  %-11s %0d\n", cname(i), model.cnt[i])};
      `uvm_info("SB", $sformatf("%0d frames checked, %0d mismatching. Model counters:\n%s",
                n_in, n_bad, s), UVM_NONE)
      `uvm_info("COV", $sformatf({"functional coverage %0.1f%%: res %0.0f, vf %0.0f, C %0.0f, AN %0.0f, ",
                "len mod 16 %0.0f, short %0.0f, vf x C x res %0.1f, AN x res %0.1f, C x len %0.1f"},
                cg.get_coverage(), cg.cp_res.get_coverage(), cg.cp_vf.get_coverage(),
                cg.cp_c.get_coverage(), cg.cp_an.get_coverage(), cg.cp_lmod.get_coverage(),
                cg.cp_short.get_coverage(), cg.x_vf_c_res.get_coverage(),
                cg.x_an_res.get_coverage(), cg.x_c_lmod.get_coverage()), UVM_NONE)
    endfunction
  endclass

  class mx_env extends uvm_env;
    `uvm_component_utils(mx_env)
    mx_agent      agt;
    mx_scoreboard sb;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      agt = mx_agent::type_id::create("agt", this);
      sb  = mx_scoreboard::type_id::create("sb", this);
    endfunction
    function void connect_phase(uvm_phase phase);
      agt.mon.in_ap.connect(sb.in_imp);
      agt.mon.out_ap.connect(sb.out_imp);
      agt.mon.stat_ap.connect(sb.stat_imp);
    endfunction
  endclass

  // --------------------------------------------------------------------------
  // Sequences
  // --------------------------------------------------------------------------
  class mx_base_seq extends uvm_sequence #(mx_item);
    `uvm_object_utils(mx_base_seq)
    mx_cfg cfg;
    function new(string name = "mx_base_seq"); super.new(name); endfunction

    function bytes_t plain_frame(int plen);
      bytes_t p = new[14 + plen];
      p[0] = 8'h02;                              // locally administered unicast DA
      for (int i = 1; i < 12; i++) p[i] = u8'($urandom);
      p[12] = 8'h08; p[13] = 8'h00;              // IPv4
      for (int i = 14; i < p.size(); i++) p[i] = u8'($urandom);
      return p;
    endfunction

    // A random installed AN
    function int pick_an();
      int a;
      do a = $urandom_range(3); while (!cfg.in_use[a]);
      return a;
    endfunction

    // Protect on the TX peer. No padding yet, so callers can edit the bytes.
    function bytes_t protect(int an, bit enc, bit sci_in_tag, int plen);
      cfg.tx.an = 2'(an); cfg.tx.encrypt = enc; cfg.tx.include_sci = sci_in_tag;
      cfg.tx.end_station = 0; cfg.tx.scb = 0;
      return cfg.tx.protect_frame(plain_frame(plen));
    endfunction

    // The MAC pads anything under 60 bytes (64 with FCS) after the ICV
    function bytes_t pad(bytes_t f);
      bytes_t z;
      if (f.size() >= 60) return f;
      z = new[60 - f.size()];
      return cat(f, z);
    endfunction

    task send(bytes_t f, string what);
      mx_item t = mx_item::type_id::create("t");
      start_item(t);
      t.frame = pad(f); t.what = what;
      finish_item(t);
    endtask

    function bytes_t flip(bytes_t f, int i, bit [7:0] m = 8'h01);
      f[i] ^= m; return f;
    endfunction
  endclass

  // Legal traffic: every installed AN, both modes, short and long, every length mod 16
  class mx_good_seq extends mx_base_seq;
    `uvm_object_utils(mx_good_seq)
    int n = 200;
    function new(string name = "mx_good_seq"); super.new(name); endfunction
    task body();
      repeat (n) begin
        int plen = ($urandom_range(9) < 3) ? $urandom_range(0, 45)     // short: SL != 0
                                           : $urandom_range(46, 300);
        if ($urandom_range(19) == 0) send(plain_frame(plen), "untagged frame");
        else send(protect(pick_an(), $urandom_range(9) < 8, $urandom_range(1), plen), "good");
      end
    endtask
  endclass

  // One frame per error class. Index math is done before padding.
  class mx_err_seq extends mx_base_seq;
    `uvm_object_utils(mx_err_seq)
    function new(string name = "mx_err_seq"); super.new(name); endfunction
    task body();
      bytes_t m;
      int a = pick_an();
      m = protect(a, 1, 1, 64);  send(flip(m, m.size()-1),  "ICV last byte flipped");
      m = protect(a, 1, 1, 64);  send(flip(m, m.size()-16), "ICV first byte flipped");
      m = protect(a, 1, 1, 64);  send(flip(m, 40),          "payload bit flipped");
      m = protect(a, 0, 1, 64);  send(flip(m, 40),          "integrity only, payload flipped");
      m = protect(a, 1, 1, 64);  send(flip(m, 40),          "bad copy first");
                                 send(m,                    "good copy, same PN");
      m = protect(a, 1, 1, 64);  send(m,                    "good");
                                 send(m,                    "replay of the last good frame");
      m = protect(a, 1, 1, 64);  send(flip(m, 14, 8'h80),   "V bit set");
      m = protect(a, 1, 1, 64);  send(flip(m, 14, 8'h40),   "ES and SC both set");
      m = protect(a, 1, 1, 64);  send(flip(m, 14, 8'h04),   "E=1, C=0 (KaY)");
      m = protect(a, 1, 1, 64);  send(flip(m, 27),          "wrong SCI");
      m = protect(a, 1, 1, 64);  m[16] = 0; m[17] = 0; m[18] = 0; m[19] = 0;
                                 send(m,                    "PN zero");
      for (int u = 0; u < 4; u++)
        if (!cfg.in_use[u]) begin
          m = protect(a, 1, 1, 64); m[14] = (m[14] & 8'hFC) | 8'(u);
          send(m, "AN not installed");
          m = protect(a, 0, 1, 64); m[14] = (m[14] & 8'hFC) | 8'(u);
          send(m, "AN not installed, integrity only");
          break;
        end
      send(plain_frame(100), "untagged frame");
      m = protect(a, 1, 1, 10);  send(flip(m, m.size()-1),  "short frame, ICV flipped");
    endtask
  endclass

  // --------------------------------------------------------------------------
  // Test: three configurations, good and error traffic in each
  // --------------------------------------------------------------------------
  class mx_full_test extends uvm_test;
    `uvm_component_utils(mx_full_test)
    mx_env env;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      env = mx_env::type_id::create("env", this);
    endfunction

    task run_phase_cfg(string name, vf_e vf, bit rp, int win, bit k256, bit [3:0] ans, int n_good);
      mx_cfg      c = mx_cfg::type_id::create(name);
      mx_good_seq g = mx_good_seq::type_id::create("good");
      mx_err_seq  e;
      c.make(vf, rp, win, k256, ans);
      `uvm_info("TEST", $sformatf("--- %s: validate=%s replay=%0d window=%0d AES-%0d ANs=%b",
                name, vf.name(), rp, win, k256 ? 256 : 128, ans), UVM_NONE)
      env.agt.drv.apply(c);
      env.sb.apply(c);
      g.cfg = c; g.n = n_good; g.start(env.agt.sqr);
      repeat (3) begin
        e = mx_err_seq::type_id::create("err");
        e.cfg = c; e.start(env.agt.sqr);
      end
      g.n = n_good / 4; g.start(env.agt.sqr);    // good traffic after the errors
      wait (env.sb.idle());
      repeat (10) @(env.agt.drv.vif.mon_cb);
    endtask

    task run_phase(uvm_phase phase);
      int bug;
      phase.raise_objection(this);
      if (!$value$plusargs("BUG=%d", bug)) bug = 0;
      `uvm_info("TEST", $sformatf("DUT planted bug: %0d", bug), UVM_NONE)
      wait (env.agt.drv.vif.rst_n);
      run_phase_cfg("strict",   VF_STRICT,   1, 0, 0, 4'b1111, 200);
      run_phase_cfg("check",    VF_CHECK,    1, 8, 1, 4'b0111, 200);
      run_phase_cfg("disabled", VF_DISABLED, 0, 0, 0, 4'b0011, 60);
      phase.drop_objection(this);
    endtask

    function void report_phase(uvm_phase phase);
      uvm_report_server rs = uvm_report_server::get_server();
      int n = rs.get_severity_count(UVM_ERROR) + rs.get_severity_count(UVM_FATAL);
      $display("LAB7 RESULT: %s (%0d error(s))", n ? "FAIL" : "PASS", n);
    endfunction
  endclass
endpackage
