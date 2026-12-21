from gen_common import ex

# ---------------------------------------------------------------------------
ex(32, 'Run-time clock source selection',
   files=[('ex32_top.sv', r'''
module ex32_top (
  input  logic       clk_cfg,
  input  logic       rst_cfg_n,
  input  logic       clk_a,
  input  logic       clk_b,
  input  logic       rst_core_n,
  input  logic       sel_wr,
  input  logic       sel_val,
  output logic [7:0] core_cnt
);
  // ---------------- clock select register ----------------
  logic clk_sel;
  always_ff @(posedge clk_cfg or negedge rst_cfg_n) begin
    if (!rst_cfg_n)  clk_sel <= 1'b0;
    else if (sel_wr) clk_sel <= sel_val;
  end

  // ---------------- core clock ----------------
  wire clk_core = clk_sel ? clk_b : clk_a;

  always_ff @(posedge clk_core or negedge rst_core_n) begin
    if (!rst_core_n) core_cnt <= '0;
    else             core_cnt <= core_cnt + 8'd1;
  end
endmodule
''')],
   spec='''
   Software selects the core clock source (`clk_a` = PLL, `clk_b` = crystal) at run
   time, for example to drop to the crystal before reprogramming the PLL. The core must
   keep running correctly across the switch-over.
   ''',
   clocks=[('clk_cfg', '50 MHz', 'config clock'),
           ('clk_a', '800 MHz', 'PLL output'),
           ('clk_b', '24 MHz', 'crystal, asynchronous to everything')],
   resets=[('rst_cfg_n', 'low', 'clk_cfg', ''),
           ('rst_core_n', 'low', 'async', 'core reset, released only when clocks are stable')],
   issues=['Glitchy combinational clock mux', 'Clock select driven from an unrelated domain'],
   doc='''
   ## Issue 1 - Plain combinational clock multiplexer

   - **Where:** {{L:ex32_top.sv:wire clk_core = clk_sel \? clk_b : clk_a}}.
   - **JG view:** **Not flagged** by JG 2019.12 with default settings. The only report is
     `no_reset_scheme` on `core_cnt`, because the core reset is async per the spec, which
     is a side finding. Inspect `check_cdc -list domains` to see how JG treats the muxed
     clock. **This is a design-review / clock-lint catch.** A clean CDC report says
     nothing about clock-tree glitches.
   - **Failure:** If `clk_sel` changes while `clk_a` is high and `clk_b` is low, the
     output drops low immediately, producing a **runt** high pulse that is shorter than
     the minimum pulse width. `core_cnt` flops may toggle on it, some not, so the counter
     state is corrupted. The same happens on the falling side.

   ## Issue 2 - The select is not synchronized to either clock

   - **Where:** `clk_sel` is a clk_cfg flop. Its edge has no relationship to clk_a or clk_b.
   - **Failure:** Even a "glitch-free" mux needs the select synchronized into **each**
     source clock domain. Otherwise the per-clock enable flops go metastable.
   - **Fix:** Use a glitch-free clock switch: synchronize `sel` into each clock domain
     with a 2FF, cross-couple the enables so one clock is fully disabled (on its falling
     edge) before the other is enabled, then OR the gated clocks. Best of all,
     instantiate the library's **clock-mux standard cell / ICG-based switch** (see ex33).
   ''')

# ---------------------------------------------------------------------------
ex(33, 'Glitch-free clock switch',
   files=[('clk_switch.sv', r'''
module clk_switch (
  input  logic clk_a,
  input  logic clk_b,
  input  logic rst_n,
  input  logic sel,          // 0 = clk_a, 1 = clk_b ; quasi-static
  output logic clk_out
);
  logic a_s1, a_en, b_s1, b_en;

  // clk_a side: enable when sel==0 and clk_b side is fully off
  always_ff @(posedge clk_a or negedge rst_n) begin
    if (!rst_n) a_s1 <= 1'b1;
    else        a_s1 <= ~sel & ~b_en;
  end
  always_ff @(negedge clk_a or negedge rst_n) begin
    if (!rst_n) a_en <= 1'b1;
    else        a_en <= a_s1;
  end

  // clk_b side: enable when sel==1 and clk_a side is fully off
  always_ff @(posedge clk_b or negedge rst_n) begin
    if (!rst_n) b_s1 <= 1'b0;
    else        b_s1 <= sel & ~a_en;
  end
  always_ff @(negedge clk_b or negedge rst_n) begin
    if (!rst_n) b_en <= 1'b0;
    else        b_en <= b_s1;
  end

  assign clk_out = (clk_a & a_en) | (clk_b & b_en);
endmodule
'''), ('ex33_top.sv', r'''
module ex33_top (
  input  logic       clk_cfg,
  input  logic       rst_cfg_n,
  input  logic       clk_a,
  input  logic       clk_b,
  input  logic       rst_sw_n,
  input  logic       rst_core_n,
  input  logic       sel_wr,
  input  logic       sel_val,
  output logic [7:0] core_cnt
);
  logic clk_sel;
  always_ff @(posedge clk_cfg or negedge rst_cfg_n) begin
    if (!rst_cfg_n)  clk_sel <= 1'b0;
    else if (sel_wr) clk_sel <= sel_val;
  end

  logic clk_core;
  clk_switch u_sw (
    .clk_a, .clk_b, .rst_n(rst_sw_n), .sel(clk_sel), .clk_out(clk_core)
  );

  always_ff @(posedge clk_core or negedge rst_core_n) begin
    if (!rst_core_n) core_cnt <= '0;
    else             core_cnt <= core_cnt + 8'd1;
  end
endmodule
''')],
   spec='''
   The same requirement as ex32 (run-time switch between PLL and crystal), implemented
   with a dedicated clock-switch block. Both source clocks are running whenever
   a switch is requested.
   ''',
   clocks=[('clk_cfg', '50 MHz', ''), ('clk_a', '800 MHz', 'PLL'),
           ('clk_b', '24 MHz', 'crystal, asynchronous')],
   resets=[('rst_cfg_n', 'low', 'clk_cfg', ''),
           ('rst_sw_n', 'low', 'async', 'clock-switch reset'),
           ('rst_core_n', 'low', 'async', 'core reset')],
   clean=True,
   issues=['CLEAN (with justified waivers): cross-coupled glitch-free clock switch'],
   doc='''
   ## Why this is functionally correct

   - Each source clock has its own enable pipeline: posedge flop (synchronizer
     stage 1) -> **negedge** flop (enable). The enable only changes while that clock
     is **low**, so the AND gate cannot chop a high phase.
   - **Cross-coupling** ({{L:clk_switch.sv:a_s1 <= ~sel & ~b_en}} /
     {{L:clk_switch.sv:b_s1 <= sel & ~a_en}}) guarantees break-before-make: the new
     clock is enabled only after the old clock's enable is observed off.
   - The OR of the two gated clocks therefore never glitches.

   ## Why the tool will still complain (and why that's OK here)

   This is the canonical "looks bad to a CDC tool" circuit. Expect JG to report:
   - `glitch_check` / combo logic before synchronizer: `~sel & ~b_en` mixes a clk_cfg
     signal with a clk_b signal in front of a clk_a flop.
   - `same_clock_phase` (SYN_DF_CKPH): posedge -> negedge synchronizer. Resolution time is
     only half a period (compare ex07, where the same structure **was** a bug).
   - `no_reset_scheme` on the switch flops and `core_cnt`: the spec lists their resets
     as raw async resets.

   **Each needs a written waiver**, for example:
   - The combo before stage 1 is a monotonic AND of two levels that only change after a
     switch request. Glitches can only delay the enable, never create a runt clock.
   - Half-cycle resolution was accepted for **this** cell, and MTBF was computed at
     800 MHz. In production, replace the RTL with the foundry's **glitch-free clock mux
     cell**, which is characterized for this.
   - `rst_sw_n`/`rst_core_n` are async; in a real SoC they come from reset synchronizers.

   **Teaching point:** A "clean" verdict sometimes means *every violation is understood
   and waived with evidence*, not *zero violations*. Compare with ex07: the same
   posedge->negedge structure is a **bug** in a safety-monitor data path and an
   **accepted** trade-off inside a clock switch.
   ''')

# ---------------------------------------------------------------------------
ex(34, 'Clock gating for an idle-able engine',
   files=[('icg_latch.sv', r'''
// Latch-based integrated clock gate (behavioural model of a library ICG).
module icg_latch (
  input  logic clk,
  input  logic en,
  input  logic test_en,
  output logic gclk
);
  logic en_l;
  always_latch if (!clk) en_l = en | test_en;
  assign gclk = clk & en_l;
endmodule
'''), ('ex34_top.sv', r'''
module ex34_top (
  input  logic       clk,
  input  logic       rst_n,
  input  logic       clk_pmu,
  input  logic       rst_pmu_n,
  input  logic       test_en,
  input  logic       eng_busy,
  input  logic       pmu_allow,
  output logic [7:0] eng_cnt,
  output logic [7:0] dsp_cnt
);
  // ---------------- engine: gated when not busy ----------------
  logic cg_en;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) cg_en <= 1'b1;
    else        cg_en <= eng_busy;
  end

  wire gclk_eng = clk & cg_en;

  always_ff @(posedge gclk_eng or negedge rst_n) begin
    if (!rst_n) eng_cnt <= '0;
    else        eng_cnt <= eng_cnt + 8'd1;
  end

  // ---------------- DSP: gated by the power manager ----------------
  logic pmu_en;
  always_ff @(posedge clk_pmu or negedge rst_pmu_n) begin
    if (!rst_pmu_n) pmu_en <= 1'b0;
    else            pmu_en <= pmu_allow;
  end

  logic gclk_dsp;
  icg_latch u_icg (.clk(clk), .en(pmu_en), .test_en(test_en), .gclk(gclk_dsp));

  always_ff @(posedge gclk_dsp or negedge rst_n) begin
    if (!rst_n) dsp_cnt <= '0;
    else        dsp_cnt <= dsp_cnt + 8'd1;
  end
endmodule
''')],
   spec='''
   Two blocks on `clk` are clock-gated to save power:
   - the engine, gated off whenever it is not busy (`eng_busy`, a `clk`-domain input)
   - the DSP, gated by an enable from the power manager on `clk_pmu`.

   `test_en` is a static DFT control (0 in mission mode).
   ''',
   clocks=[('clk', '1 GHz', 'functional clock'), ('clk_pmu', '32 MHz', 'PMU clock, asynchronous')],
   resets=[('rst_n', 'low', 'clk', ''), ('rst_pmu_n', 'low', 'clk_pmu', '')],
   issues=['AND-gate clock gating without latch (glitch)', 'ICG enable from an asynchronous domain'],
   constraints_extra='''
   check_cdc -clock_domain -port {eng_busy} -clock_signal clk
   check_cdc -signal_config -add_constant {{test_en 0}}
   ''',
   doc='''
   ## Issue 1 - Clock gated with a bare AND gate

   - **Where:** {{L:ex34_top.sv:wire gclk_eng = clk & cg_en}}.
   - **JG view:** **Not flagged** by JG 2019.12. Clock-gating style is a lint/STA
     (clock-gating check) topic. **This is a review catch.**
   - **Failure:** `cg_en` is launched on the **rising** edge of `clk`, so it changes while
     `clk` is **high**. When `cg_en` falls, the high phase of `gclk_eng` is truncated
     (a runt pulse). When it rises mid-high-phase, an extra short pulse appears. Flops on
     `gclk_eng` can double-clock or partially clock.
   - **Fix:** Use a latch-based ICG (the library cell) like `icg_latch`. The latch is
     transparent while clk is low, so the enable can only change while the gated
     clock is low.

   ## Issue 2 - ICG enable comes straight from the PMU clock domain

   - **Where:** {{L:ex34_top.sv:icg_latch u_icg \(.clk\(clk\), .en\(pmu_en\)}}. `pmu_en` is a
     clk_pmu flop.
   - **JG view:** `latch_cdc` (CDC_PR_LTCH) at `u_icg.en_l`: an async signal is captured
     by a latch.
   - **Failure:** The latch closes on clk's rising edge. If `pmu_en` changes near that
     moment, the latch goes metastable **and its output is a clock enable**. A metastable
     enable can produce a runt clock edge on `gclk_dsp`, which is the worst place for
     metastability because every downstream flop sees it.
   - **Fix:** Synchronize `pmu_en` into `clk` with a 2FF (or 3FF at 1 GHz) first, then drive
     the ICG enable with the synchronized value.
   ''')
