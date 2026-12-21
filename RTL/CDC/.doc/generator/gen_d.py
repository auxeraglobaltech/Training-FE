from gen_common import ex

# ---------------------------------------------------------------------------
ex(15, 'Packet-drop event counter',
   files=[('ex15_top.sv', r'''
module ex15_top (
  input  logic        clk_net,
  input  logic        rst_net_n,
  input  logic        clk_stat,
  input  logic        rst_stat_n,
  input  logic        pkt_drop,      // 1-cycle strobe in clk_net
  output logic [15:0] drop_count
);
  // register the strobe so the crossing starts at a flop
  logic drop_q;
  always_ff @(posedge clk_net or negedge rst_net_n) begin
    if (!rst_net_n) drop_q <= 1'b0;
    else            drop_q <= pkt_drop;
  end

  logic drop_s, drop_s_d;
  cdc_sync_2ff u_sync (
    .clk_dst  (clk_stat),
    .rst_dst_n(rst_stat_n),
    .d_async  (drop_q),
    .q_sync   (drop_s)
  );

  always_ff @(posedge clk_stat or negedge rst_stat_n) begin
    if (!rst_stat_n) begin
      drop_s_d   <= 1'b0;
      drop_count <= '0;
    end else begin
      drop_s_d <= drop_s;
      if (drop_s & ~drop_s_d) drop_count <= drop_count + 16'd1;
    end
  end
endmodule
''')],
   spec='''
   The network pipeline emits a single-cycle `pkt_drop` strobe for each dropped
   packet. A statistics block on a slower clock must count **every** drop.
   Drops are separated by at least 4 `clk_net` cycles.
   ''',
   clocks=[('clk_net', '500 MHz', 'fast'), ('clk_stat', '50 MHz', 'slow, asynchronous')],
   resets=[('rst_net_n', 'low', 'clk_net', ''), ('rst_stat_n', 'low', 'clk_stat', '')],
   lib=['sync'],
   issues=['Fast->slow pulse through 2FF (pulse lost)'],
   doc='''
   ## Issue 1 - Single-cycle pulse from a fast domain through a level synchronizer

   - **Where:** `drop_q` is high for one 2 ns clk_net cycle and goes into a 2FF on a
     20 ns clock: {{L:ex15_top.sv:cdc_sync_2ff u_sync}}.
   - **JG view (structural):** This often **passes**. JG sees a clean NDFF from a
     flop. The structure is correct; the **protocol** is not.
     The bug is found by:
     - `check_cdc -protocol_check -generate` and proving the generated
       "source stable for N destination cycles" property. It fails.
     - Or a reviewer comparing pulse width to destination period.
   - **Failure:** The 2 ns pulse falls between two 20 ns sampling edges about 90% of the
     time, so most drops are never counted. The rest may be caught metastably.
     Simulation with a pulse that happens to line up with the clock edge can pass.
   - **Fix:** Use a toggle pulse synchronizer (`lib/cdc_pulse_sync.sv`). Each drop flips a
     level and the destination detects edges. **Also check the spacing:** drops can come
     every 4 clk_net cycles (8 ns), much faster than clk_stat can see two separate
     toggles (about 3 x 20 ns). A toggle sync would merge them (see ex17). The real fix
     is to **count in the source domain** and send the count across as Gray code
     (ex14), or to use an async FIFO.
   - **Rule of thumb:** A level synchronizer needs the input stable for >= ~1.5
     destination periods. Pulse synchronizers need pulses spaced >= ~3 destination
     periods apart. Faster than that, use a counter or FIFO.
   ''')

# ---------------------------------------------------------------------------
ex(16, 'Doorbell from a mailbox to a fast core',
   files=[('ex16_top.sv', r'''
module ex16_top (
  input  logic       clk_mb,
  input  logic       rst_mb_n,
  input  logic       clk_core,
  input  logic       rst_core_n,
  input  logic       ring,          // 1-cycle doorbell write strobe in clk_mb
  output logic [7:0] doorbells
);
  logic ring_q;
  always_ff @(posedge clk_mb or negedge rst_mb_n) begin
    if (!rst_mb_n) ring_q <= 1'b0;
    else           ring_q <= ring;
  end

  logic ring_core;
  cdc_pulse_sync u_ps (
    .clk_src  (clk_mb),
    .rst_src_n(rst_mb_n),
    .pulse_src(ring_q),
    .clk_dst  (clk_core),
    .rst_dst_n(rst_core_n),
    .pulse_dst(ring_core)
  );

  always_ff @(posedge clk_core or negedge rst_core_n) begin
    if (!rst_core_n)    doorbells <= '0;
    else if (ring_core) doorbells <= doorbells + 8'd1;
  end
endmodule
''')],
   spec='''
   A mailbox register write rings a doorbell. The core must see exactly one
   pulse per ring. Software rings at most once every 10 `clk_mb` cycles (enforced
   by the bus protocol).
   ''',
   clocks=[('clk_mb', '100 MHz', ''), ('clk_core', '600 MHz', 'asynchronous')],
   resets=[('rst_mb_n', 'low', 'clk_mb', ''), ('rst_core_n', 'low', 'clk_core', '')],
   lib=['pulse'],
   clean=True,
   issues=['CLEAN: toggle pulse synchronizer with legal spacing'],
   constraints_extra='''
   # Spec: software rings at most once every 10 clk_mb cycles (needed for PROTO=1)
   assume -env -name ring_spacing {@(posedge clk_mb) ring |=> !ring [*9]}
   ''',
   doc='''
   ## Why this is clean

   - `ring` is registered ({{L:ex16_top.sv:ring_q <= ring}}) before it reaches the
     toggle flop, so there is no combinational glitch risk.
   - `cdc_pulse_sync` turns each pulse into a **level change** (toggle). Only that
     1-bit level crosses, through a 2FF chain, and the destination XORs adjacent
     stages to recreate a 1-cycle pulse.
   - Spacing: pulses are >= 10 x 10 ns = 100 ns apart. The destination needs
     about 3 x 1.67 ns = 5 ns to see each toggle. That is a huge margin.
   - The slow -> fast direction means the pulse could even have been sent as a level, but
     the toggle scheme is more robust and works in both directions as long as
     the spacing holds.

   ## Expected tool behaviour

   - Structural run: a **pulse** scheme and no violations.
   - `PROTO=1`: the generated pulse checks (input pulse width, spacing, output pulse
     width) only pass once the spec's spacing guarantee is given to the tool as an
     assumption (`assume -env ... ring |=> !ring [*9]` in the reference constraints).
     Without it, JG finds counterexamples with back-to-back rings. That is an **environment**
     counterexample, not a design bug. Telling the two apart is the lesson.
   - Discussion: what would break if software rang the doorbell every cycle? (See ex17.)
   ''')

# ---------------------------------------------------------------------------
ex(17, 'Credit return from a fast egress port',
   files=[('egress_port.sv', r'''
module egress_port (
  input  logic clk_eg,
  input  logic rst_eg_n,
  input  logic flit_sent,      // may be asserted every cycle during a burst
  output logic credit_ret
);
  always_ff @(posedge clk_eg or negedge rst_eg_n) begin
    if (!rst_eg_n) credit_ret <= 1'b0;
    else           credit_ret <= flit_sent;
  end
endmodule
'''), ('ex17_top.sv', r'''
module ex17_top (
  input  logic       clk_eg,
  input  logic       rst_eg_n,
  input  logic       clk_core,
  input  logic       rst_core_n,
  input  logic       flit_sent,
  input  logic       flit_issue,
  output logic [4:0] credits,
  output logic       credit_underflow
);
  logic credit_ret, credit_ret_core;

  egress_port u_eg (.clk_eg, .rst_eg_n, .flit_sent, .credit_ret);

  cdc_pulse_sync u_ps (
    .clk_src  (clk_eg),
    .rst_src_n(rst_eg_n),
    .pulse_src(credit_ret),
    .clk_dst  (clk_core),
    .rst_dst_n(rst_core_n),
    .pulse_dst(credit_ret_core)
  );

  always_ff @(posedge clk_core or negedge rst_core_n) begin
    if (!rst_core_n) begin
      credits          <= 5'd16;
      credit_underflow <= 1'b0;
    end else begin
      case ({flit_issue, credit_ret_core})
        2'b10:   credits <= credits - 5'd1;
        2'b01:   credits <= credits + 5'd1;
        default: ;
      endcase
      if (flit_issue && credits == 0) credit_underflow <= 1'b1;
    end
  end
endmodule
''')],
   spec='''
   The core issues flits and spends a credit for each one. The egress port returns
   one credit per flit it sends. The port can send a flit **every** `clk_eg` cycle
   during a burst. Lost credits eventually deadlock the link.
   ''',
   clocks=[('clk_eg', '400 MHz', ''), ('clk_core', '100 MHz', 'asynchronous')],
   resets=[('rst_eg_n', 'low', 'clk_eg', ''), ('rst_core_n', 'low', 'clk_core', '')],
   lib=['pulse'],
   issues=['Pulse synchronizer overrun: back-to-back pulses merge/lost'],
   doc='''
   ## Issue 1 - Toggle pulse synchronizer driven faster than it can carry

   - **Where:** `credit_ret` can be high on consecutive clk_eg cycles
     ({{L:egress_port.sv:credit_ret <= flit_sent}}) and drives a single
     `cdc_pulse_sync` ({{L:ex17_top.sv:cdc_pulse_sync u_ps}}).
   - **JG view (structural):** A clean **pulse** scheme. JG does **not** know how
     often the source pulses. This is a **protocol** bug: it is found with
     `check_cdc -protocol_check` (the pulse-spacing property) or with formal/simulation
     on the generated assertions, not by structural CDC.
   - **Failure:** Two back-to-back credits toggle `tgl_src` 0->1->0 within 5 ns. clk_core
     samples every 10 ns, so it may never see the 1. **Both** credits are lost. Three
     pulses in a row are seen as one. Credits leak, `credits` decays to 0, and the
     link deadlocks after enough bursts.
   - **Fix:** Don't send events across a CDC as pulses when they can come back-to-back:
     - Keep a credit **counter** in clk_eg and send it across in Gray code. The
       destination takes the difference from the last value (ex14 pattern).
     - Or push credit tokens through a small async FIFO.
     - Or add backpressure so the port can't send faster than the sync allows.
   ''')

# ---------------------------------------------------------------------------
ex(18, 'Configuration word transfer with 4-phase handshake',
   files=[('hs_src.sv', r'''
module hs_src (
  input  logic        clk_s,
  input  logic        rst_s_n,
  input  logic        send,
  input  logic [31:0] send_data,
  input  logic        ack_async,
  output logic        req,
  output logic [31:0] data,
  output logic        ready
);
  typedef enum logic [1:0] {IDLE, WAIT_ACK, WAIT_ACK_LOW} st_t;
  st_t  st;
  logic ack_s;

  cdc_sync_2ff u_sync_ack (
    .clk_dst(clk_s), .rst_dst_n(rst_s_n), .d_async(ack_async), .q_sync(ack_s)
  );

  assign ready = (st == IDLE);

  always_ff @(posedge clk_s or negedge rst_s_n) begin
    if (!rst_s_n) begin
      st   <= IDLE;
      req  <= 1'b0;
      data <= '0;
    end else begin
      case (st)
        IDLE:         if (send)   begin data <= send_data; req <= 1'b1; st <= WAIT_ACK; end
        WAIT_ACK:     if (ack_s)  begin req  <= 1'b0;                  st <= WAIT_ACK_LOW; end
        WAIT_ACK_LOW: if (!ack_s) begin                                 st <= IDLE; end
        default:                  st <= IDLE;
      endcase
    end
  end
endmodule
'''), ('hs_dst.sv', r'''
module hs_dst (
  input  logic        clk_d,
  input  logic        rst_d_n,
  input  logic        req_async,
  input  logic [31:0] data_async,
  output logic        ack,
  output logic        valid,
  output logic [31:0] q
);
  logic req_s;

  cdc_sync_2ff u_sync_req (
    .clk_dst(clk_d), .rst_dst_n(rst_d_n), .d_async(req_async), .q_sync(req_s)
  );

  always_ff @(posedge clk_d or negedge rst_d_n) begin
    if (!rst_d_n) begin
      ack   <= 1'b0;
      valid <= 1'b0;
      q     <= '0;
    end else begin
      valid <= 1'b0;
      if (req_s && !ack) begin
        q     <= data_async;   // stable: source holds data while req/ack high
        valid <= 1'b1;
        ack   <= 1'b1;
      end else if (!req_s && ack) begin
        ack   <= 1'b0;
      end
    end
  end
endmodule
'''), ('ex18_top.sv', r'''
module ex18_top (
  input  logic        clk_s,
  input  logic        rst_s_n,
  input  logic        clk_d,
  input  logic        rst_d_n,
  input  logic        send,
  input  logic [31:0] send_data,
  output logic        ready,
  output logic        valid,
  output logic [31:0] q
);
  logic        req, ack;
  logic [31:0] data;

  hs_src u_src (.clk_s, .rst_s_n, .send, .send_data, .ack_async(ack),
                .req, .data, .ready);
  hs_dst u_dst (.clk_d, .rst_d_n, .req_async(req), .data_async(data),
                .ack, .valid, .q);
endmodule
''')],
   spec='''
   A 32-bit configuration word is moved from `clk_s` to `clk_d` with a full
   4-phase req/ack handshake. The sender may only issue `send` when `ready` is high.
   ''',
   clocks=[('clk_s', '100 MHz', ''), ('clk_d', '133 MHz', 'asynchronous')],
   resets=[('rst_s_n', 'low', 'clk_s', ''), ('rst_d_n', 'low', 'clk_d', '')],
   lib=['sync'],
   clean=True,
   issues=['CLEAN: 4-phase req/ack handshake'],
   doc='''
   ## Why this is clean

   - Only `req` and `ack` cross as control, each through its own 2FF
     ({{L:hs_dst.sv:u_sync_req}}, {{L:hs_src.sv:u_sync_ack}}).
   - `data` is loaded **only in IDLE** ({{L:hs_src.sv:IDLE:         if \(send\)}}) and held
     until the handshake fully closes (`ack` low again). By the time `req_s` is seen high
     in clk_d, `data` has been stable for at least 2 destination cycles, so capturing it
     without a synchronizer is safe.
   - 4-phase: req up -> ack up -> req down -> ack down. Every edge is acknowledged,
     so nothing is lost no matter what the clock ratio is.

   ## Expected tool behaviour

   - JG should recognize a **handshake** scheme (or NDFF on req/ack plus a
     data path qualified by the synchronized `req`, reported as a sync-enabler /
     `mux_ndff`-like scheme). The 32-bit data crossing is **not** a violation because it
     is qualified.
   - If JG reports the data bits as `no_scheme`, the trainee should explain the
     qualifier and, if needed, register the scheme with
     `check_cdc -scheme -add handshake -map {...}`.
   - Cost: about 4 synchronizer latencies per word. Good for config, bad for streaming.
   ''')

# ---------------------------------------------------------------------------
ex(19, 'Sample-rate update handshake',
   files=[('rate_src.sv', r'''
module rate_src (
  input  logic        clk_s,
  input  logic        rst_s_n,
  input  logic        wr,
  input  logic [15:0] wr_data,
  input  logic        ack_async,
  output logic        req,
  output logic [15:0] data
);
  logic ack_s;

  cdc_sync_2ff u_sync_ack (
    .clk_dst(clk_s), .rst_dst_n(rst_s_n), .d_async(ack_async), .q_sync(ack_s)
  );

  // Holding register always reflects the latest software value.
  always_ff @(posedge clk_s or negedge rst_s_n) begin
    if (!rst_s_n)  data <= 16'd48000;
    else if (wr)   data <= wr_data;
  end

  always_ff @(posedge clk_s or negedge rst_s_n) begin
    if (!rst_s_n)              req <= 1'b0;
    else if (wr)               req <= 1'b1;
    else if (ack_s)            req <= 1'b0;
  end
endmodule
'''), ('rate_dst.sv', r'''
module rate_dst (
  input  logic        clk_d,
  input  logic        rst_d_n,
  input  logic        req_async,
  input  logic [15:0] data_async,
  output logic        ack,
  output logic [15:0] rate
);
  logic req_s, req_s_d;

  cdc_sync_2ff u_sync_req (
    .clk_dst(clk_d), .rst_dst_n(rst_d_n), .d_async(req_async), .q_sync(req_s)
  );

  always_ff @(posedge clk_d or negedge rst_d_n) begin
    if (!rst_d_n) begin
      req_s_d <= 1'b0;
      rate    <= 16'd48000;
      ack     <= 1'b0;
    end else begin
      req_s_d <= req_s;
      if (req_s & ~req_s_d) rate <= data_async;
      ack <= req_s;
    end
  end
endmodule
'''), ('ex19_top.sv', r'''
module ex19_top (
  input  logic        clk_s,
  input  logic        rst_s_n,
  input  logic        clk_d,
  input  logic        rst_d_n,
  input  logic        wr,
  input  logic [15:0] wr_data,
  output logic [15:0] rate
);
  logic        req, ack;
  logic [15:0] data;

  rate_src u_src (.clk_s, .rst_s_n, .wr, .wr_data, .ack_async(ack), .req, .data);
  rate_dst u_dst (.clk_d, .rst_d_n, .req_async(req), .data_async(data), .ack, .rate);
endmodule
''')],
   spec='''
   Software writes a new sample rate (in Hz). The audio domain must always run at
   **exactly** the last value software wrote. Software may write again at any time,
   including immediately after a previous write.
   ''',
   clocks=[('clk_s', '200 MHz', 'bus clock'), ('clk_d', '24.576 MHz', 'audio clock, asynchronous')],
   resets=[('rst_s_n', 'low', 'clk_s', ''), ('rst_d_n', 'low', 'clk_d', '')],
   lib=['sync'],
   issues=['Data changes while handshake in flight', 'Handshake not closed (req re-raised before ack low)'],
   doc='''
   ## Issue 1 - Data register changes while the handshake is in flight

   - **Where:** {{L:rate_src.sv:else if \(wr\)   data <= wr_data}}. `data` is updated on
     **every** write, with no check that a transfer is pending. The destination samples it
     at {{L:rate_dst.sv:if \(req_s & ~req_s_d\) rate <= data_async}}.
   - **JG view:** The data bits may be accepted as qualified by `req_s` (handshake /
     sync-enabler scheme). JG cannot see that the source **violates the stability
     assumption**. A protocol check (`check_cdc -protocol_check`, "data stable while
     req high") fails. This is mainly a **review/protocol** catch.
   - **Failure:** clk_s is 8x faster. Two writes 3 ns apart change `data` while the
     audio domain is sampling it. 16 bits change asynchronously, so `rate` can capture a
     mix such as 44100/48000 -> 48100 Hz. The audio clocking runs at a nonsense rate.

   ## Issue 2 - Handshake not closed: `req` can be re-raised while `ack` is still high

   - **Where:** {{L:rate_src.sv:else if \(wr\)               req <= 1'b1}} has priority over
     the ack-drop path. Nothing waits for `ack` to go **low**.
   - **Failure:** Write #1 -> req=1. ack_s rises -> req=0. Write #2 arrives
     before the destination has seen req fall, so req goes back to 1. In clk_d, `req_s`
     never goes low, so there is **no rising edge** and write #2 is lost. `rate` is
     stuck at the older value although software wrote a newer one. That breaks the
     "last written value" requirement.
   - **Fix (both issues):** Add a `busy` state. Accept `wr` into a pending/shadow register,
     launch only from IDLE, hold `data` until ack has gone high **and** low again (ex18),
     then launch the pending value if there is one. Or send data through a 1-deep
     async FIFO.
   ''')

# ---------------------------------------------------------------------------
ex(20, 'Coefficient update using a synchronized load strobe',
   files=[('coef_tx.sv', r'''
module coef_tx (
  input  logic        clk_a,
  input  logic        rst_a_n,
  input  logic        coef_wr,
  input  logic [23:0] coef_wdata,
  output logic [23:0] coef_hold,
  output logic        load_tgl
);
  always_ff @(posedge clk_a or negedge rst_a_n) begin
    if (!rst_a_n) begin
      coef_hold <= '0;
      load_tgl  <= 1'b0;
    end else if (coef_wr) begin
      coef_hold <= coef_wdata;
      load_tgl  <= ~load_tgl;
    end
  end
endmodule
'''), ('coef_rx.sv', r'''
module coef_rx (
  input  logic        clk_b,
  input  logic        rst_b_n,
  input  logic        load_tgl_async,
  input  logic [23:0] coef_async,
  output logic [23:0] coef
);
  logic tgl_s, tgl_s_d;

  cdc_sync_2ff u_sync (
    .clk_dst(clk_b), .rst_dst_n(rst_b_n), .d_async(load_tgl_async), .q_sync(tgl_s)
  );

  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) begin
      tgl_s_d <= 1'b0;
      coef    <= '0;
    end else begin
      tgl_s_d <= tgl_s;
      if (tgl_s ^ tgl_s_d) coef <= coef_async;
    end
  end
endmodule
'''), ('ex20_top.sv', r'''
module ex20_top (
  input  logic        clk_a,
  input  logic        rst_a_n,
  input  logic        clk_b,
  input  logic        rst_b_n,
  input  logic        coef_wr,
  input  logic [23:0] coef_wdata,
  output logic [23:0] coef
);
  logic [23:0] coef_hold;
  logic        load_tgl;

  coef_tx u_tx (.clk_a, .rst_a_n, .coef_wr, .coef_wdata, .coef_hold, .load_tgl);
  coef_rx u_rx (.clk_b, .rst_b_n, .load_tgl_async(load_tgl), .coef_async(coef_hold), .coef);
endmodule
''')],
   spec='''
   A filter coefficient is written in `clk_a` and must reach `clk_b`. A coefficient
   DMA engine can write a new coefficient on **every** `clk_a` cycle for a block of 64
   coefficients (only the last one matters, but the intermediate values must never
   be corrupted).
   ''',
   clocks=[('clk_a', '400 MHz', 'DMA/bus clock'), ('clk_b', '100 MHz', 'filter clock, asynchronous')],
   resets=[('rst_a_n', 'low', 'clk_a', ''), ('rst_b_n', 'low', 'clk_b', '')],
   lib=['sync'],
   issues=['No data-hold window: qualified data overwritten before capture', 'Toggle merge on back-to-back writes'],
   doc='''
   This is a correct *structure* (toggle-qualified data, also called sync-enabler or
   MUX-recirculation) used under a traffic pattern that breaks its assumptions.

   ## Issue 1 - Qualified data is not held long enough

   - **Where:** {{L:coef_tx.sv:coef_hold <= coef_wdata}} can update every clk_a cycle, but
     `coef_rx` samples it 2-3 clk_b cycles (20-30 ns = 8-12 clk_a cycles) after the toggle
     at {{L:coef_rx.sv:if \(tgl_s \^ tgl_s_d\) coef <= coef_async}}.
   - **JG view:** Structurally OK (sync-enabler / mux-ndff scheme). The bug is in
     the **data-stability protocol**: "data must not change from the toggle until
     the destination captures it". A protocol check fails here.
   - **Failure:** During a burst, `coef_hold` is changing at exactly the moment clk_b
     captures it. All 24 bits are sampled asynchronously, so a corrupt coefficient
     (a mix of two writes) can be loaded. That is precisely what the spec forbids.

   ## Issue 2 - Back-to-back toggles cancel out

   - **Where:** {{L:coef_tx.sv:load_tgl  <= ~load_tgl}} on consecutive cycles.
   - **Failure:** An even number of writes between two clk_b samples leaves `load_tgl`
     unchanged, so no edge is detected and the final coefficient may **never** be loaded.
   - **Fix:** Add an ack (handshake) or a "busy" back-pressure so a new write isn't
     launched until the previous one is captured. Keep a pending register for the
     latest value and launch it once the channel is free. Or use an async FIFO and
     let the destination drain it.
   ''')

# ---------------------------------------------------------------------------
ex(21, 'Threshold register using MUX-recirculation sync',
   files=[('ex21_top.sv', r'''
module ex21_top (
  input  logic        clk_a,
  input  logic        rst_a_n,
  input  logic        clk_b,
  input  logic        rst_b_n,
  input  logic        thr_wr,
  input  logic [11:0] thr_wdata,
  input  logic [11:0] level_b,
  output logic        busy_a,
  output logic        over_thr
);
  // ---------------- source (clk_a) ----------------
  logic [11:0] thr_hold;
  logic        req_tgl, ack_tgl_s, ack_tgl_a;

  always_ff @(posedge clk_a or negedge rst_a_n) begin
    if (!rst_a_n) begin
      thr_hold <= 12'hFFF;
      req_tgl  <= 1'b0;
    end else if (thr_wr && !busy_a) begin
      thr_hold <= thr_wdata;
      req_tgl  <= ~req_tgl;
    end
  end

  logic ack_tgl;   // from clk_b
  cdc_sync_2ff u_sync_ack (
    .clk_dst(clk_a), .rst_dst_n(rst_a_n), .d_async(ack_tgl), .q_sync(ack_tgl_a)
  );
  assign busy_a = req_tgl ^ ack_tgl_a;

  // ---------------- destination (clk_b) ----------------
  logic        req_tgl_b;
  logic [11:0] thr_b;

  cdc_sync_2ff u_sync_req (
    .clk_dst(clk_b), .rst_dst_n(rst_b_n), .d_async(req_tgl), .q_sync(req_tgl_b)
  );

  wire load_b = req_tgl_b ^ ack_tgl;

  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) begin
      thr_b   <= 12'hFFF;
      ack_tgl <= 1'b0;
      over_thr <= 1'b0;
    end else begin
      thr_b    <= load_b ? thr_hold : thr_b;     // MUX recirculation
      if (load_b) ack_tgl <= req_tgl_b;
      over_thr <= (level_b > thr_b);
    end
  end
endmodule
''')],
   spec='''
   Software writes a 12-bit threshold. The comparator in `clk_b` must always use a
   threshold that software really wrote. `busy_a` tells software when the previous
   update is still in flight; writes while busy are ignored. `level_b` is a primary
   input in the `clk_b` domain.
   ''',
   clocks=[('clk_a', '50 MHz', ''), ('clk_b', '250 MHz', 'asynchronous')],
   resets=[('rst_a_n', 'low', 'clk_a', ''), ('rst_b_n', 'low', 'clk_b', '')],
   lib=['sync'],
   clean=True,
   issues=['CLEAN: MUX-recirculation with toggle req/ack'],
   constraints_extra='''
   check_cdc -clock_domain -port {level_b} -clock_signal clk_b
   ''',
   doc='''
   ## Why this is clean

   - **Data held stable:** `thr_hold` only changes when `!busy_a`
     ({{L:ex21_top.sv:else if \(thr_wr && !busy_a\)}}). `busy_a` stays high from the toggle
     until the ack toggle comes back, so the data cannot change while it is being captured.
   - **Single control bit crosses each way** (`req_tgl`, `ack_tgl`), each through a 2FF.
     These are 2-phase (toggle) handshakes, so no edge is lost.
   - **MUX recirculation:** {{L:ex21_top.sv:thr_b    <= load_b \? thr_hold : thr_b}}. The
     destination flop either keeps its value or loads `thr_hold`, and the select is a
     synchronized signal. When `load_b` is 1, `thr_hold` has been stable for >= 2 clk_b
     cycles.
   - The comparator only uses `thr_b`, never `thr_hold`.

   ## Expected tool behaviour

   - JG should recognize a `mux_ndff` / sync-enabler scheme for `thr_hold -> thr_b`
     and NDFF schemes for both toggles.
   - Compare with ex22 (select not synchronized) and ex20 (no back-pressure).
   ''')

# ---------------------------------------------------------------------------
ex(22, 'Timer reload value with a load-enable mux',
   files=[('ex22_top.sv', r'''
module ex22_top (
  input  logic        clk_bus,
  input  logic        rst_bus_n,
  input  logic        clk_tmr,
  input  logic        rst_tmr_n,
  input  logic        reload_wr,
  input  logic [15:0] reload_wdata,
  output logic        tick
);
  // ---------------- bus domain ----------------
  logic [15:0] reload_val;
  logic        reload_upd;

  always_ff @(posedge clk_bus or negedge rst_bus_n) begin
    if (!rst_bus_n) begin
      reload_val <= 16'd1000;
      reload_upd <= 1'b0;
    end else begin
      reload_upd <= reload_wr;
      if (reload_wr) reload_val <= reload_wdata;
    end
  end

  // ---------------- timer domain ----------------
  logic [15:0] reload_tmr, cnt;

  always_ff @(posedge clk_tmr or negedge rst_tmr_n) begin
    if (!rst_tmr_n) reload_tmr <= 16'd1000;
    else            reload_tmr <= reload_upd ? reload_val : reload_tmr;
  end

  always_ff @(posedge clk_tmr or negedge rst_tmr_n) begin
    if (!rst_tmr_n) begin
      cnt  <= 16'd1000;
      tick <= 1'b0;
    end else if (cnt == 0) begin
      cnt  <= reload_tmr;
      tick <= 1'b1;
    end else begin
      cnt  <= cnt - 16'd1;
      tick <= 1'b0;
    end
  end
endmodule
''')],
   spec='''
   Software writes a 16-bit reload value. The timer uses it from the next reload.
   Writes are rare (at most one per millisecond).
   ''',
   clocks=[('clk_bus', '200 MHz', ''), ('clk_tmr', '32 MHz', 'asynchronous')],
   resets=[('rst_bus_n', 'low', 'clk_bus', ''), ('rst_tmr_n', 'low', 'clk_tmr', '')],
   issues=['MUX-recirculation with unsynchronized select'],
   doc='''
   ## Issue 1 - Recirculation-mux select comes straight from the other domain

   - **Where:** {{L:ex22_top.sv:reload_tmr <= reload_upd \? reload_val : reload_tmr}}.
     `reload_upd` is a clk_bus flop used as the mux select in clk_tmr with **no
     synchronizer**. It is also only 5 ns wide, against a 31 ns destination period.
   - **JG view:** `glitch_check` (CNV_ST_GLCH) at `reload_tmr`. The mux combines async
     data with an async select. There is also `sync_chain_logic` at `cnt` and a fanout
     warning on `reload_upd`. No synchronizer is recognized anywhere on this path.
   - **Failure:**
     1. The 5 ns `reload_upd` pulse is missed most of the time, so the new value is never
        taken (this is the same pulse-loss as ex15).
     2. When it is caught, it may be caught in the **same** cycle `reload_val` is changing
        (both launch on the same clk_bus edge). The timer loads a corrupt reload
        value, and the mux select itself may be metastable, so each of the 16 bits picks
        differently.
   - **Fix:** Convert `reload_upd` into a toggle or level, synchronize it with a 2FF,
     edge-detect in clk_tmr and use **that** as the select (ex21). Because the select
     arrives 2+ cycles after `reload_val` settles, the data is stable when it is captured.
   ''')
