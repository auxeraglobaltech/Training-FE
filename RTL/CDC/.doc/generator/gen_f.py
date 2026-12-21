from gen_common import ex

# ---------------------------------------------------------------------------
ex(27, 'Power-on reset distribution for two domains',
   files=[('rst_ctrl.sv', r'''
module rst_ctrl (
  input  logic clk_a,
  input  logic clk_b,
  input  logic por_n,
  output logic rst_a_n,
  output logic rst_b_n
);
  cdc_reset_sync u_rs_a (.clk(clk_a), .rst_async_n(por_n), .rst_sync_n(rst_a_n));
  cdc_reset_sync u_rs_b (.clk(clk_b), .rst_async_n(por_n), .rst_sync_n(rst_b_n));
endmodule
'''), ('ex27_top.sv', r'''
module ex27_top (
  input  logic       clk_a,
  input  logic       clk_b,
  input  logic       por_n,
  input  logic       go,
  output logic [2:0] state_a,
  output logic [7:0] cnt_b
);
  logic rst_a_n, rst_b_n;

  rst_ctrl u_rst (.clk_a, .clk_b, .por_n, .rst_a_n, .rst_b_n);

  // One-hot sequencer in clk_a
  always_ff @(posedge clk_a or negedge rst_a_n) begin
    if (!rst_a_n)             state_a <= 3'b001;
    else if (go)              state_a <= {state_a[1:0], state_a[2]};
  end

  // Free-running counter in clk_b
  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) cnt_b <= '0;
    else          cnt_b <= cnt_b + 8'd1;
  end
endmodule
''')],
   spec='''
   A single asynchronous power-on reset `por_n` (from a pad / POR cell) must
   reset two clock domains. All flops must leave reset **in the same clock cycle of
   their own domain**. A one-hot FSM must never be seen with 0 or 2 bits set.
   `go` is a primary input in the `clk_a` domain.
   ''',
   clocks=[('clk_a', '200 MHz', ''), ('clk_b', '75 MHz', 'asynchronous')],
   resets=[('por_n', 'low', 'async', 'raw pad reset, asserts/deasserts at any time')],
   lib=['rst'], clean=True,
   issues=['CLEAN: per-domain reset synchronizers'],
   constraints_extra='''
   check_cdc -clock_domain -port {go} -clock_signal clk_a
   ''',
   doc='''
   ## Why this is clean

   - Each domain has its **own** reset synchronizer clocked by **its own** clock
     ({{L:rst_ctrl.sv:u_rs_a}}, {{L:rst_ctrl.sv:u_rs_b}}).
   - `cdc_reset_sync` asserts **asynchronously**, so the domain is reset immediately
     even without a clock. It **de-asserts synchronously**: the release passes through 2
     flops whose D is tied to 1, so release is aligned to a clock edge and meets
     recovery/removal timing.
   - All functional flops use the synchronized reset only. `por_n` touches nothing but
     the synchronizer flops.
   - Two domains releasing in different absolute cycles is fine because they are
     asynchronous to each other anyway. If an ordering is needed (B must come out
     after A), add a reset sequencer (discussion point).

   ## Expected tool behaviour

   - `check_cdc -reset -find` returns **2 reset synchronizers** (type "Sync Deassert"),
     and there are 0 violations.
   - Note for trainers: an earlier version of `lib/cdc_reset_sync.sv` used a vector
     shift register (`rst_q[1:0]`). JG 2019.12 recognized the scheme but still reported
     `no_reset_scheme` on the vector. Separately named flops avoid that.
   ''')

# ---------------------------------------------------------------------------
ex(28, 'Reset for a protocol engine',
   files=[('proto_fsm.sv', r'''
module proto_fsm (
  input  logic       clk,
  input  logic       rst_n,
  input  logic       start,
  input  logic       done,
  output logic [3:0] state_oh
);
  localparam logic [3:0] IDLE = 4'b0001, ARM = 4'b0010, RUN = 4'b0100, FLUSH = 4'b1000;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) state_oh <= IDLE;
    else case (state_oh)
      IDLE:    if (start) state_oh <= ARM;
      ARM:                state_oh <= RUN;
      RUN:     if (done)  state_oh <= FLUSH;
      FLUSH:              state_oh <= IDLE;
      default:            state_oh <= IDLE;
    endcase
  end
endmodule
'''), ('ex28_top.sv', r'''
module ex28_top (
  input  logic       clk_sys,
  input  logic       clk_proto,
  input  logic       por_n,
  input  logic       start,
  input  logic       done,
  output logic [3:0] state_oh,
  output logic [7:0] beat_cnt,
  output logic [7:0] sys_cnt
);
  // System domain reset
  logic rst_sys_n;
  cdc_reset_sync u_rs_sys (.clk(clk_sys), .rst_async_n(por_n), .rst_sync_n(rst_sys_n));

  always_ff @(posedge clk_sys or negedge rst_sys_n) begin
    if (!rst_sys_n) sys_cnt <= '0;
    else            sys_cnt <= sys_cnt + 8'd1;
  end

  // Protocol engine
  proto_fsm u_fsm (
    .clk(clk_proto), .rst_n(por_n), .start, .done, .state_oh
  );

  // Beat counter for the protocol engine
  always_ff @(posedge clk_proto or negedge rst_sys_n) begin
    if (!rst_sys_n)       beat_cnt <= '0;
    else if (state_oh[2]) beat_cnt <= beat_cnt + 8'd1;
  end
endmodule
''')],
   spec='''
   A protocol engine (one-hot FSM + beat counter) runs on `clk_proto`. The system
   logic runs on `clk_sys`. Both are reset by the asynchronous pad reset `por_n`.
   The one-hot FSM must never have 0 or 2 bits set. `start`/`done` are primary inputs
   in `clk_proto`.
   ''',
   clocks=[('clk_sys', '100 MHz', ''), ('clk_proto', '312.5 MHz', 'asynchronous')],
   resets=[('por_n', 'low', 'async', 'raw pad reset')],
   lib=['rst'],
   issues=['Async reset de-asserts directly into a domain (no reset sync)',
           'Reset synchronized to the wrong clock'],
   constraints_extra='''
   check_cdc -clock_domain -port {start done} -clock_signal clk_proto
   ''',
   doc='''
   ## Issue 1 - Raw asynchronous reset used directly by the FSM

   - **Where:** {{L:ex28_top.sv:\.clk\(clk_proto\), \.rst_n\(por_n\)}}.
   - **JG view:** `no_reset_scheme` (RST_NO_SYNC) on `u_fsm.state_oh[*]`.
   - **Failure:** `por_n` rises at an arbitrary time. If it rises within the
     recovery/removal window of a `clk_proto` edge, some `state_oh` flops leave reset on
     this edge and some on the next. The FSM is one-hot, and IDLE is 0001. If
     `start` is high, bit0 may clear (leaving IDLE) while bit1 is still held in reset,
     giving `0000`, an illegal state with no exit except via `default`. Worse cases
     give 2-hot states. Recovery/removal timing cannot be met on a signal that
     has no clock relationship.

   ## Issue 2 - Reset synchronized to `clk_sys` but used in `clk_proto`

   - **Where:** {{L:ex28_top.sv:always_ff @\(posedge clk_proto or negedge rst_sys_n\)}}.
     `rst_sys_n` is synchronous to **clk_sys**, but it resets a clk_proto flop.
   - **JG view:** `reset_sync_domain` (RST_RS_SYND) at `beat_cnt`, plus
     `different_reset` (RDC_RS_DFRS) from `u_fsm.state_oh[2]` to `beat_cnt`.
   - **Failure:** For clk_proto, the de-assertion of `rst_sys_n` is just as asynchronous
     as `por_n`. The 8 `beat_cnt` flops can leave reset in different cycles, which is the
     same problem as issue 1.
   - **Fix:** Add `cdc_reset_sync u_rs_proto (.clk(clk_proto), .rst_async_n(por_n), ...)`
     and use its output for **every** clk_proto flop (FSM and beat counter).
   ''')

# ---------------------------------------------------------------------------
ex(29, 'Watchdog and software reset for an accelerator',
   files=[('ex29_top.sv', r'''
module ex29_top (
  input  logic       clk_cfg,
  input  logic       rst_cfg_n,
  input  logic       clk_acc,
  input  logic       rst_acc_n,
  input  logic       sw_rst_wr,
  input  logic       sw_rst_val,
  input  logic       wdt_kick,
  input  logic       acc_go,
  output logic [7:0] acc_cnt,
  output logic       acc_alive
);
  // ---------------- config domain ----------------
  logic       sw_rst;
  logic [9:0] wdt;
  logic       wdt_bite;

  always_ff @(posedge clk_cfg or negedge rst_cfg_n) begin
    if (!rst_cfg_n)     sw_rst <= 1'b0;
    else if (sw_rst_wr) sw_rst <= sw_rst_val;
  end

  always_ff @(posedge clk_cfg or negedge rst_cfg_n) begin
    if (!rst_cfg_n) begin
      wdt      <= '0;
      wdt_bite <= 1'b0;
    end else begin
      wdt      <= wdt_kick ? '0 : wdt + 10'd1;
      wdt_bite <= (wdt == 10'h3FF);
    end
  end

  // ---------------- accelerator reset ----------------
  wire acc_rst_n = rst_acc_n & ~sw_rst & ~wdt_bite;

  always_ff @(posedge clk_acc or negedge acc_rst_n) begin
    if (!acc_rst_n) begin
      acc_cnt   <= '0;
      acc_alive <= 1'b0;
    end else begin
      acc_alive <= 1'b1;
      if (acc_go) acc_cnt <= acc_cnt + 8'd1;
    end
  end
endmodule
''')],
   spec='''
   The accelerator is reset by its functional reset `rst_acc_n`, by a software
   reset bit, or by a watchdog bite. The software reset bit and watchdog live in the
   config domain. `acc_go` is a primary input in `clk_acc`.
   ''',
   clocks=[('clk_cfg', '50 MHz', ''), ('clk_acc', '700 MHz', 'asynchronous')],
   resets=[('rst_cfg_n', 'low', 'clk_cfg', ''), ('rst_acc_n', 'low', 'clk_acc', '')],
   issues=['Combinational (glitchy) asynchronous reset',
           'Reset sourced from another clock domain, de-asserted asynchronously'],
   constraints_extra='''
   check_cdc -clock_domain -port {acc_go} -clock_signal clk_acc
   ''',
   doc='''
   ## Issue 1 - Asynchronous reset built from combinational logic

   - **Where:** {{L:ex29_top.sv:wire acc_rst_n = rst_acc_n & ~sw_rst & ~wdt_bite}}.
   - **JG view:** `reset_pair_logic` (RST_RS_PLGC) at `acc_cnt` and `acc_alive`.
   - **Failure:** An asynchronous reset pin responds to **any** glitch. If `sw_rst` falls
     while `wdt_bite` rises in the same clk_cfg cycle (or simply due to unequal
     clk->q/route delays of the AND inputs), `acc_rst_n` can produce a sub-ns low pulse
     that resets **part** of the accelerator: some flops see it and others don't. The
     state is then partially reset and corrupted.

   ## Issue 2 - Reset from the config domain released asynchronously into clk_acc

   - **Where:** Same line. `sw_rst` and `wdt_bite` are clk_cfg flops that de-assert
     relative to clk_cfg, not clk_acc. Nothing re-times the de-assertion.
   - **JG view:** `no_reset_scheme` (RST_NO_SYNC) for the acc flops from sources
     `sw_rst`/`wdt_bite`.
   - **Failure:** Recovery/removal violation on release, the same as ex28. Flops leave
     reset in different clk_acc cycles.
   - **Fix:** Register the OR of the reset requests in clk_cfg (glitch-free source).
     Then feed it as the **async input of a reset synchronizer clocked by clk_acc**
     (combined with `rst_acc_n`):

   ```systemverilog
   always_ff @(posedge clk_cfg or negedge rst_cfg_n)
     if (!rst_cfg_n) acc_rst_req <= 1'b0; else acc_rst_req <= sw_rst | wdt_bite;
   wire acc_rst_raw_n = rst_acc_n & ~acc_rst_req;          // only flop outputs
   cdc_reset_sync u_rs (.clk(clk_acc), .rst_async_n(acc_rst_raw_n), .rst_sync_n(acc_rst_n));
   ```
   The AND of two **flop outputs** feeding only the synchronizer's async pin is the
   accepted pattern. Assertion may glitch harmlessly (it only resets, and fully), and
   release is synchronized.
   ''')

# ---------------------------------------------------------------------------
ex(30, 'Subsystem soft reset with a shared clock',
   files=[('ex30_top.sv', r'''
module ex30_top (
  input  logic       clk,
  input  logic       rst_main_n,
  input  logic       rst_sub_n,     // subsystem soft reset (synchronized to clk)
  input  logic       sub_wr,
  input  logic [7:0] sub_wdata,
  output logic [7:0] main_q,
  output logic [7:0] main_acc
);
  // ---------------- subsystem (soft-resettable) ----------------
  logic [7:0] sub_reg;
  always_ff @(posedge clk or negedge rst_sub_n) begin
    if (!rst_sub_n)  sub_reg <= 8'hA5;
    else if (sub_wr) sub_reg <= sub_wdata;
  end

  // ---------------- main logic (only reset at power-on) ----------------
  always_ff @(posedge clk or negedge rst_main_n) begin
    if (!rst_main_n) begin
      main_q   <= '0;
      main_acc <= '0;
    end else begin
      main_q   <= sub_reg;
      main_acc <= main_acc + sub_reg;
    end
  end
endmodule
''')],
   spec='''
   A subsystem register block can be soft-reset (`rst_sub_n`) at **any time** while the
   main logic keeps running. Both share the same clock `clk`. `rst_sub_n` is
   asserted asynchronously and de-asserted synchronously to `clk` (it comes from a
   reset synchronizer outside this block). `rst_main_n` is only asserted at power-on.
   `sub_wr`/`sub_wdata` are primary inputs in `clk`.
   ''',
   clocks=[('clk', '500 MHz', 'single clock')],
   resets=[('rst_main_n', 'low', 'clk', 'power-on only'),
           ('rst_sub_n', 'low', 'clk', 'soft reset, asserted asynchronously at any time')],
   issues=['Reset-domain crossing (RDC): async reset assertion in source corrupts running destination'],
   constraints_extra='''
   check_cdc -clock_domain -port {sub_wr sub_wdata} -clock_signal clk
   ''',
   doc='''
   This is a **Reset Domain Crossing (RDC)**. There is only one clock, so a CDC-only
   mindset says "no crossing here". The hazard comes from the reset.

   ## Issue 1 - Asynchronous assertion of `rst_sub_n` corrupts the running main logic

   - **Where:** `sub_reg` (reset by `rst_sub_n`) feeds `main_q`/`main_acc` (reset by
     `rst_main_n`) at {{L:ex30_top.sv:main_acc <= main_acc \+ sub_reg}}.
   - **JG view:** `different_reset` RDC violation(s) on `sub_reg -> main_q` and
     `sub_reg -> main_acc`. Note this is only reported because the two resets are
     declared as separate resets. Run `check_cdc -reset -find` and look at the RDC pairs.
   - **Failure:** Soft-reset **assertion** is asynchronous. `sub_reg` changes to 0xA5 at an
     arbitrary moment, possibly right at a `clk` edge, while `main_*` is **not** in reset.
     `main_q`/`main_acc` then sample a changing value and can go metastable or
     capture a mix of old and 0xA5 bits. `main_acc` keeps that corruption forever.
     The synchronous de-assertion does not help: the problem is the **assertion**.
   - **Fix (one of):**
     - **Isolate:** Gate the crossing during sub-reset with an isolation enable that goes
       low (in clk) **before** `rst_sub_n` asserts, and high after it de-asserts. That needs
       a reset sequencer that requests isolation, waits, then asserts the reset.
     - **Reset ordering:** If main is always reset together with sub, the crossing is
       safe. Declare the order (`check_cdc -reset -set_order`) and prove it.
     - Make `sub_reg` synchronously reset by a request that is synchronous to clk.
   ''')

# ---------------------------------------------------------------------------
ex(31, 'Status synchronizer inside a retention domain',
   files=[('stat_bridge.sv', r'''
module stat_bridge (
  input  logic clk_dst,
  input  logic rst_dst_n,
  input  logic rst_src_n,
  input  logic stat_async,
  output logic stat_sync
);
  // Synchronizer is reset with the source so a stale status is cleared
  // as soon as the source side is reset.
  cdc_sync_2ff u_sync (
    .clk_dst  (clk_dst),
    .rst_dst_n(rst_src_n),
    .d_async  (stat_async),
    .q_sync   (stat_sync)
  );
endmodule
'''), ('ex31_top.sv', r'''
module ex31_top (
  input  logic clk_a,
  input  logic rst_a_n,
  input  logic clk_b,
  input  logic por_b_n,
  input  logic set_stat,
  input  logic clr_stat,
  output logic stat_seen
);
  // ---------------- domain A ----------------
  logic stat_a;
  always_ff @(posedge clk_a or negedge rst_a_n) begin
    if (!rst_a_n)      stat_a <= 1'b0;
    else if (set_stat) stat_a <= 1'b1;
    else if (clr_stat) stat_a <= 1'b0;
  end

  // ---------------- domain B reset (local single-flop synchronizer) -------
  logic rst_b_q, rst_b_n;
  always_ff @(posedge clk_b or negedge por_b_n) begin
    if (!por_b_n) rst_b_q <= 1'b0;
    else          rst_b_q <= 1'b1;
  end
  assign rst_b_n = rst_b_q;

  // ---------------- domain B ----------------
  logic stat_b;
  stat_bridge u_br (
    .clk_dst(clk_b), .rst_dst_n(rst_b_n), .rst_src_n(rst_a_n),
    .stat_async(stat_a), .stat_sync(stat_b)
  );

  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) stat_seen <= 1'b0;
    else          stat_seen <= stat_b;
  end
endmodule
''')],
   spec='''
   Domain A drives a status flag that domain B observes. Domain A can be reset
   independently (`rst_a_n`, already synchronized to `clk_a`). Domain B is reset from a
   raw pad reset `por_b_n` through a local reset synchronizer.
   ''',
   clocks=[('clk_a', '150 MHz', ''), ('clk_b', '400 MHz', 'asynchronous')],
   resets=[('rst_a_n', 'low', 'clk_a', 'independent domain-A reset'),
           ('por_b_n', 'low', 'async', 'raw pad reset for domain B')],
   lib=['sync'],
   issues=['Synchronizer reset by the source-domain reset', 'Single-flop reset synchronizer'],
   doc='''
   ## Issue 1 - The destination synchronizer is reset by the **source** reset

   - **Where:** {{L:stat_bridge.sv:\.rst_dst_n\(rst_src_n\)}} inside `stat_bridge`. The
     port is even named `rst_dst_n`, but the instance passes `rst_src_n`. The top
     connects `rst_a_n` at {{L:ex31_top.sv:\.rst_src_n\(rst_a_n\)}}.
   - **JG view:** `reset_sync_domain` (RST_RS_SYND) and `no_reset_scheme` on
     `u_br.u_sync.sync_q[*]`, plus `different_reset` (RDC_RS_DFRS) toward `stat_seen`.
   - **Failure:** `rst_a_n` de-asserts synchronously to **clk_a**, which is asynchronous
     to clk_b. That causes recovery/removal violations on the clk_b synchronizer flops.
     On assertion, the synchronizer output drops asynchronously into `stat_seen`, which is
     reset by a different reset, so it can go metastable (RDC). The "clear stale status"
     intent is valid, but it must be done by synchronizing a *clear request*, not by
     borrowing the other domain's reset.
   - **Fix:** `.rst_dst_n(rst_dst_n)`. If the stale status matters, send A's reset state
     as a normal synchronized level.

   ## Issue 2 - Reset synchronizer with only one flop

   - **Where:** {{L:ex31_top.sv:else          rst_b_q <= 1'b1}}. One flop, used directly as
     `rst_b_n`.
   - **JG view:** `no_reset_scheme` (RST_NO_SYNC) at `rst_b_q`. JG does not accept one
     flop as a reset synchronizer.
   - **Failure:** The single flop samples the async release of `por_b_n`, so it can go
     metastable. Its output drives the async reset pins of all of domain B, and some
     flops will interpret it as released while others see it as still in reset.
   - **Fix:** Use `cdc_reset_sync` (2+ flops).
   ''')
