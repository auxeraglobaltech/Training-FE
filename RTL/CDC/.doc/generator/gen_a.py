from gen_common import ex

# ---------------------------------------------------------------------------
ex(1, 'Link-up status into the system domain',
   files=[('phy_link_mon.sv', r'''
module phy_link_mon (
  input  logic clk_phy,
  input  logic rst_phy_n,
  input  logic rx_aligned,
  output logic link_up
);
  logic [7:0] good_cnt;

  always_ff @(posedge clk_phy or negedge rst_phy_n) begin
    if (!rst_phy_n) begin
      good_cnt <= '0;
      link_up  <= 1'b0;
    end else if (!rx_aligned) begin
      good_cnt <= '0;
      link_up  <= 1'b0;
    end else if (good_cnt != 8'hFF) begin
      good_cnt <= good_cnt + 8'd1;
    end else begin
      link_up  <= 1'b1;
    end
  end
endmodule
'''), ('ex01_top.sv', r'''
module ex01_top (
  input  logic       clk_phy,
  input  logic       rst_phy_n,
  input  logic       clk_sys,
  input  logic       rst_sys_n,
  input  logic       rx_aligned,
  input  logic       tx_req,
  input  logic [7:0] tx_data,
  output logic       tx_valid,
  output logic [7:0] tx_q,
  output logic       link_err
);
  logic link_up;

  phy_link_mon u_mon (
    .clk_phy   (clk_phy),
    .rst_phy_n (rst_phy_n),
    .rx_aligned(rx_aligned),
    .link_up   (link_up)
  );

  // Traffic is only forwarded once the link is up.
  always_ff @(posedge clk_sys or negedge rst_sys_n) begin
    if (!rst_sys_n) begin
      tx_valid <= 1'b0;
      tx_q     <= '0;
      link_err <= 1'b0;
    end else begin
      tx_valid <= tx_req & link_up;
      if (tx_req & link_up) tx_q <= tx_data;
      link_err <= tx_req & ~link_up;
    end
  end
endmodule
''')],
   spec='''
   A PHY-side monitor declares `link_up` after 255 consecutive aligned cycles.
   The system side forwards transmit requests only when the link is up and
   flags `link_err` when a request arrives while the link is down.
   ''',
   clocks=[('clk_phy', '312.5 MHz', 'recovered PHY clock'),
           ('clk_sys', '200 MHz', 'system clock, asynchronous to clk_phy')],
   resets=[('rst_phy_n', 'low', 'clk_phy', 'async assert'),
           ('rst_sys_n', 'low', 'clk_sys', 'async assert')],
   issues=['Missing synchronizer (1-bit)'],
   doc='''
   ## Issue 1 - Single-bit control crosses with no synchronizer

   - **Where:** `link_up` (driven in {{L:phy_link_mon.sv:link_up  <= 1'b1}}) is
     sampled directly by `clk_sys` flops at {{L:ex01_top.sv:tx_valid <= tx_req & link_up}}.
   - **Category:** Missing synchronizer / unsynchronized single-bit CDC.
   - **JG view:** `no_scheme` (CDC_NO_SYNC) from `u_mon.link_up` to `tx_valid`, `tx_q`, `link_err`.
   - **Failure:** `link_up` changes at an arbitrary time relative to `clk_sys`. The
     `tx_valid`, `tx_q` and `link_err` flops can go metastable. Because `link_up`
     fans out to **three** destinations (plus the `tx_q` enable), each can resolve
     differently in the same cycle. For example, `tx_valid=1` while `link_err=1`,
     or `tx_valid=1` while `tx_q` did not load.
   - **Fix:** Synchronize once, then fan out the synchronized copy:

   ```systemverilog
   logic link_up_sys;
   cdc_sync_2ff u_sync (.clk_dst(clk_sys), .rst_dst_n(rst_sys_n),
                        .d_async(link_up), .q_sync(link_up_sys));
   // use link_up_sys everywhere in clk_sys
   ```
   `link_up` is a level that changes rarely and comes straight from a flop, so a
   2FF synchronizer is the right scheme.
   ''')

# ---------------------------------------------------------------------------
ex(2, 'Runtime gain register for a DSP datapath',
   files=[('cfg_regs.sv', r'''
module cfg_regs (
  input  logic       clk_cfg,
  input  logic       rst_cfg_n,
  input  logic       wr_en,
  input  logic [1:0] wr_addr,
  input  logic [7:0] wr_data,
  output logic [7:0] gain,
  output logic [7:0] offset
);
  always_ff @(posedge clk_cfg or negedge rst_cfg_n) begin
    if (!rst_cfg_n) begin
      gain   <= 8'h10;
      offset <= 8'h00;
    end else if (wr_en) begin
      case (wr_addr)
        2'd0: gain   <= wr_data;
        2'd1: offset <= wr_data;
        default: ;
      endcase
    end
  end
endmodule
'''), ('dsp_scale.sv', r'''
module dsp_scale (
  input  logic        clk_dsp,
  input  logic        rst_dsp_n,
  input  logic        in_valid,
  input  logic [11:0] in_sample,
  input  logic [7:0]  gain,
  input  logic [7:0]  offset,
  output logic        out_valid,
  output logic [19:0] out_sample
);
  always_ff @(posedge clk_dsp or negedge rst_dsp_n) begin
    if (!rst_dsp_n) begin
      out_valid  <= 1'b0;
      out_sample <= '0;
    end else begin
      out_valid <= in_valid;
      if (in_valid) out_sample <= in_sample * gain + {12'd0, offset};
    end
  end
endmodule
'''), ('ex02_top.sv', r'''
module ex02_top (
  input  logic        clk_cfg,
  input  logic        rst_cfg_n,
  input  logic        clk_dsp,
  input  logic        rst_dsp_n,
  input  logic        wr_en,
  input  logic [1:0]  wr_addr,
  input  logic [7:0]  wr_data,
  input  logic        in_valid,
  input  logic [11:0] in_sample,
  output logic        out_valid,
  output logic [19:0] out_sample
);
  logic [7:0] gain, offset;

  cfg_regs u_cfg (
    .clk_cfg, .rst_cfg_n, .wr_en, .wr_addr, .wr_data, .gain, .offset
  );

  dsp_scale u_dsp (
    .clk_dsp, .rst_dsp_n, .in_valid, .in_sample, .gain, .offset,
    .out_valid, .out_sample
  );
endmodule
''')],
   spec='''
   Software writes `gain` and `offset` through a simple config port at any time,
   **including while samples are streaming**. The DSP block computes
   `out = in * gain + offset` on every valid sample.
   ''',
   clocks=[('clk_cfg', '50 MHz', 'register/config clock'),
           ('clk_dsp', '491.52 MHz', 'sample clock, asynchronous to clk_cfg')],
   resets=[('rst_cfg_n', 'low', 'clk_cfg', ''), ('rst_dsp_n', 'low', 'clk_dsp', '')],
   issues=['Multi-bit bus with no synchronization'],
   doc='''
   ## Issue 1 - Multi-bit configuration bus crosses with no synchronization

   - **Where:** `gain[7:0]` and `offset[7:0]` from {{L:cfg_regs.sv:2'd0: gain}} are
     used directly in the `clk_dsp` datapath at {{L:dsp_scale.sv:out_sample <= in_sample}}.
   - **Category:** Unsynchronized multi-bit bus (data coherency + metastability).
   - **JG view:** `no_scheme` on 16 source bits -> `out_sample`.
   - **Failure:** The spec says the registers change **while streaming**. A write
     from 0x0F to 0x10 changes 5 bits. During the transition the DSP can capture
     any mix of old and new bits (0x00, 0x1F, ...) and produce a sample with a
     wildly wrong gain. On top of that, every `out_sample` bit can go metastable.
     Even if the bus were "quasi-static", calling it that is only legal when
     software guarantees the DSP is idle during writes. This spec does not.
   - **Fix (one of):**
     1. **Handshake/MUX-recirculation sync:** `cfg_regs` raises a `cfg_upd`
        toggle after a write. The DSP synchronizes the toggle with a 2FF,
        detects the edge, and loads shadow copies of `gain`/`offset` in one
        `clk_dsp` cycle. The data has been stable for 2+ cycles by then (see ex21).
     2. Change the spec to "write only while the DSP is disabled", then declare
        the bus quasi-static with a constraint (see ex35).
   ''')

# ---------------------------------------------------------------------------
ex(3, 'Peripheral interrupt status/clear registers',
   files=[('periph_irq.sv', r'''
module periph_irq (
  input  logic       clk_per,
  input  logic       rst_per_n,
  input  logic [3:0] evt,          // single-cycle event strobes
  input  logic [3:0] w1c_clear,    // write-1-to-clear from register block
  output logic [3:0] irq_status
);
  always_ff @(posedge clk_per or negedge rst_per_n) begin
    if (!rst_per_n) irq_status <= '0;
    else            irq_status <= (irq_status & ~w1c_clear) | evt;
  end
endmodule
'''), ('cpu_regif.sv', r'''
module cpu_regif (
  input  logic        clk_cpu,
  input  logic        rst_cpu_n,
  input  logic        psel,
  input  logic        pwrite,
  input  logic [3:0]  paddr,
  input  logic [31:0] pwdata,
  output logic [31:0] prdata,
  input  logic [3:0]  irq_status,
  input  logic [3:0]  irq_mask,
  output logic [3:0]  w1c_clear,
  output logic        irq
);
  // Read mux
  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) prdata <= '0;
    else if (psel && !pwrite) begin
      case (paddr)
        4'h0:    prdata <= {28'd0, irq_status};
        4'h4:    prdata <= {28'd0, irq_mask};
        default: prdata <= '0;
      endcase
    end
  end

  // Write-1-to-clear strobe
  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) w1c_clear <= '0;
    else            w1c_clear <= (psel && pwrite && paddr == 4'h0) ? pwdata[3:0] : 4'd0;
  end

  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) irq <= 1'b0;
    else            irq <= |(irq_status & irq_mask);
  end
endmodule
'''), ('ex03_top.sv', r'''
module ex03_top (
  input  logic        clk_per,
  input  logic        rst_per_n,
  input  logic        clk_cpu,
  input  logic        rst_cpu_n,
  input  logic [3:0]  evt,
  input  logic        psel,
  input  logic        pwrite,
  input  logic [3:0]  paddr,
  input  logic [31:0] pwdata,
  output logic [31:0] prdata,
  output logic        irq
);
  logic [3:0] irq_status, w1c_clear;
  logic [3:0] irq_mask;

  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n)                          irq_mask <= '0;
    else if (psel && pwrite && paddr == 4'h4) irq_mask <= pwdata[3:0];
  end

  periph_irq u_per (
    .clk_per, .rst_per_n, .evt, .w1c_clear, .irq_status
  );

  cpu_regif u_reg (
    .clk_cpu, .rst_cpu_n, .psel, .pwrite, .paddr, .pwdata, .prdata,
    .irq_status, .irq_mask, .w1c_clear, .irq
  );
endmodule
''')],
   spec='''
   A peripheral running on `clk_per` latches four event strobes into sticky
   `irq_status` bits. The CPU reads status at offset 0x0, writes 1s to offset 0x0
   to clear bits (W1C), and programs a mask at offset 0x4. `irq` goes to the
   interrupt controller in the CPU domain.
   ''',
   clocks=[('clk_per', '24 MHz', 'peripheral clock'),
           ('clk_cpu', '400 MHz', 'CPU/APB clock, asynchronous to clk_per')],
   resets=[('rst_per_n', 'low', 'clk_per', ''), ('rst_cpu_n', 'low', 'clk_cpu', '')],
   issues=['Status bus read with no sync (per->cpu)',
           'W1C clear pulse fast->slow with no sync (cpu->per)'],
   doc='''
   This example has crossings in **both directions**.

   ## Issue 1 - Status bits read in the CPU domain without synchronization

   - **Where:** `irq_status` (clk_per) feeds `prdata` at {{L:cpu_regif.sv:4'h0:    prdata}} and
     `irq` at {{L:cpu_regif.sv:irq <= \|\(irq_status}}.
   - **JG view:** `no_scheme` from `u_per.irq_status[*]` to `prdata[3:0]` and to `irq`.
     JG may also report **convergence** (four async bits OR-reduced into `irq`).
   - **Failure:** Metastability on `irq` goes straight to the interrupt controller.
     The read value can also differ from what `irq` saw in the same cycle.
   - **Fix:** Synchronize each status bit with a 2FF into clk_cpu before both the read
     mux and the IRQ logic. The bits are independent sticky flags, so per-bit
     synchronization is acceptable here: coherency between bits is not required.

   ## Issue 2 - Single-cycle W1C clear pulse crosses fast -> slow with no sync

   - **Where:** `w1c_clear` is a 1-cycle pulse in clk_cpu ({{L:cpu_regif.sv:w1c_clear <= \(psel}})
     consumed by clk_per at {{L:periph_irq.sv:irq_status <= \(irq_status}}.
   - **JG view:** `no_scheme` from `u_reg.w1c_clear[*]` to `u_per.irq_status[*]`.
   - **Failure:** clk_cpu is about 16x faster than clk_per, so a 2.5 ns pulse is usually
     **missed completely** and the interrupt can never be cleared (an IRQ storm).
     When it is caught, it can be caught metastably.
     A plain 2FF synchronizer would **not** fix this. The pulse is narrower than the
     destination period.
   - **Fix:** Use a toggle pulse synchronizer (`lib/cdc_pulse_sync.sv`) per clear bit,
     or a req/ack handshake that holds the clear value until clk_per acknowledges it.
   ''')

# ---------------------------------------------------------------------------
ex(4, 'DMA busy flag polled by the CPU',
   files=[('ex04_top.sv', r'''
module ex04_top (
  input  logic clk_dma,
  input  logic rst_dma_n,
  input  logic clk_cpu,
  input  logic rst_cpu_n,
  input  logic dma_start,
  input  logic dma_done,
  input  logic cpu_kick,
  output logic kick_accepted,
  output logic kick_blocked
);
  // ---------------- DMA domain ----------------
  logic dma_busy;
  always_ff @(posedge clk_dma or negedge rst_dma_n) begin
    if (!rst_dma_n)     dma_busy <= 1'b0;
    else if (dma_start) dma_busy <= 1'b1;
    else if (dma_done)  dma_busy <= 1'b0;
  end

  // ---------------- CPU domain ----------------
  // Re-time busy into the CPU clock before using it.
  logic busy_cpu;
  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) busy_cpu <= 1'b0;
    else            busy_cpu <= dma_busy;
  end

  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) begin
      kick_accepted <= 1'b0;
      kick_blocked  <= 1'b0;
    end else begin
      kick_accepted <= cpu_kick & ~busy_cpu;
      kick_blocked  <= cpu_kick &  busy_cpu;
    end
  end
endmodule
''')],
   spec='''
   A DMA engine raises `dma_busy` while a transfer is in progress. The CPU side
   accepts a new kick only when the DMA is not busy.
   ''',
   clocks=[('clk_dma', '533 MHz', 'DMA clock'),
           ('clk_cpu', '800 MHz', 'CPU clock, asynchronous to clk_dma')],
   resets=[('rst_dma_n', 'low', 'clk_dma', ''), ('rst_cpu_n', 'low', 'clk_cpu', '')],
   issues=['Single-flop synchronizer'],
   doc='''
   ## Issue 1 - Single-stage "synchronizer"

   - **Where:** {{L:ex04_top.sv:busy_cpu <= dma_busy}} is the only flop between the
     domains, and its output feeds logic directly at {{L:ex04_top.sv:kick_accepted <= cpu_kick}}.
   - **Category:** Insufficient synchronizer depth / metastable output used by logic.
   - **JG view:** `sync_chain_logic` (SYN_DF_SLGC) + `sync_chain_fanout` (SYN_DF_FOUT) at
     `kick_accepted`. JG treats `busy_cpu` as stage 1 of a chain whose "stage 2" is
     functional logic with fanout. Either way: no valid 2FF synchronizer exists.
   - **Failure:** `busy_cpu` can still be metastable at the next `clk_cpu` edge. The
     metastable value fans out to **two** flops, which can resolve differently:
     `kick_accepted=1` *and* `kick_blocked=1` in the same cycle. That is impossible
     by design, and the protocol logic downstream breaks. At 800 MHz a 1-flop design
     has an MTBF of seconds or minutes, not years.
   - **Fix:** Add a second (at 800 MHz consider a third) stage with no logic between the
     stages and no fanout from the first stage. Use `cdc_sync_2ff #(.STAGES(2 or 3))`.
   ''')

# ---------------------------------------------------------------------------
ex(5, 'Idle indication for a power controller',
   files=[('xfer_engine.sv', r'''
module xfer_engine (
  input  logic clk_eng,
  input  logic rst_eng_n,
  input  logic push,
  input  logic pop,
  input  logic job_start,
  input  logic job_end,
  output logic fifo_empty,
  output logic eng_idle
);
  logic [3:0] count;

  always_ff @(posedge clk_eng or negedge rst_eng_n) begin
    if (!rst_eng_n) count <= '0;
    else case ({push, pop})
      2'b10:   count <= count + 4'd1;
      2'b01:   count <= count - 4'd1;
      default: ;
    endcase
  end

  always_ff @(posedge clk_eng or negedge rst_eng_n) begin
    if (!rst_eng_n) begin
      fifo_empty <= 1'b1;
      eng_idle   <= 1'b1;
    end else begin
      fifo_empty <= (count == 4'd0) || (count == 4'd1 && pop && !push);
      if (job_start)    eng_idle <= 1'b0;
      else if (job_end) eng_idle <= 1'b1;
    end
  end
endmodule
'''), ('ex05_top.sv', r'''
module ex05_top (
  input  logic clk_eng,
  input  logic rst_eng_n,
  input  logic clk_pmu,
  input  logic rst_pmu_n,
  input  logic push,
  input  logic pop,
  input  logic job_start,
  input  logic job_end,
  output logic pwr_down_ok
);
  logic fifo_empty, eng_idle;
  logic quiet_pmu;

  xfer_engine u_eng (
    .clk_eng, .rst_eng_n, .push, .pop, .job_start, .job_end,
    .fifo_empty, .eng_idle
  );

  // Engine is quiet when nothing is queued and no job is active.
  wire quiet = fifo_empty & eng_idle;

  cdc_sync_2ff u_sync (
    .clk_dst  (clk_pmu),
    .rst_dst_n(rst_pmu_n),
    .d_async  (quiet),
    .q_sync   (quiet_pmu)
  );

  always_ff @(posedge clk_pmu or negedge rst_pmu_n) begin
    if (!rst_pmu_n) pwr_down_ok <= 1'b0;
    else            pwr_down_ok <= quiet_pmu;
  end
endmodule
''')],
   spec='''
   The power management unit may gate the engine when it reports quiet
   (FIFO empty **and** no job active). Gating while the engine is busy corrupts data.
   ''',
   clocks=[('clk_eng', '600 MHz', 'engine clock'),
           ('clk_pmu', '32 MHz', 'always-on PMU clock, asynchronous')],
   resets=[('rst_eng_n', 'low', 'clk_eng', ''), ('rst_pmu_n', 'low', 'clk_pmu', '')],
   lib=['sync'],
   issues=['Combinational logic before synchronizer (glitch)'],
   doc='''
   ## Issue 1 - Combinational logic in front of the synchronizer

   - **Where:** {{L:ex05_top.sv:wire quiet = fifo_empty & eng_idle}} feeds `u_sync.d_async`.
   - **Category:** Glitch on the CDC path / combo logic before the synchronizer.
   - **JG view:** `ndff` scheme found, but with a **glitch / combo-logic** violation
     on the source (e.g. `combo_logic` / CDC_GLITCH). The source is not a single flop.
   - **Failure:** `fifo_empty` and `eng_idle` are two different flops. When
     `job_start` and `push` happen together, `eng_idle` falls and `fifo_empty` falls,
     but their clock-to-Q and routing delays differ. For a few hundred ps `quiet`
     can glitch high. The PMU synchronizer samples **asynchronously**, so it can
     catch the glitch. Then `pwr_down_ok` pulses and the PMU gates a **busy** engine.
     A synchronous design would never see this glitch; only an asynchronous
     sampler can catch it.
   - **Fix:** Register `quiet` in clk_eng **before** the crossing:

   ```systemverilog
   logic quiet_q;
   always_ff @(posedge clk_eng or negedge rst_eng_n)
     if (!rst_eng_n) quiet_q <= 1'b1; else quiet_q <= fifo_empty & eng_idle;
   // feed quiet_q into cdc_sync_2ff
   ```
   ''')

# ---------------------------------------------------------------------------
ex(6, 'Hand-written request synchronizer',
   files=[('req_rx.sv', r'''
module req_rx (
  input  logic clk_b,
  input  logic rst_b_n,
  input  logic req_a,        // level from domain A
  input  logic hold_a,       // level from domain A
  input  logic en_b,
  output logic req_b,
  output logic hold_b_n,
  output logic early_seen
);
  // request synchronizer
  logic req_s1, req_s2;
  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) begin
      req_s1 <= 1'b0;
      req_s2 <= 1'b0;
    end else begin
      req_s1 <= req_a;
      req_s2 <= req_s1;
    end
  end

  // Early indication for the performance counter.
  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) early_seen <= 1'b0;
    else          early_seen <= req_s1 & en_b;
  end

  assign req_b = req_s2;

  // hold synchronizer, active-low output required downstream
  logic hold_s1, hold_s2;
  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) begin
      hold_s1 <= 1'b0;
      hold_s2 <= 1'b1;
    end else begin
      hold_s1 <= hold_a;
      hold_s2 <= ~hold_s1 | ~en_b;
    end
  end

  assign hold_b_n = hold_s2;
endmodule
'''), ('ex06_top.sv', r'''
module ex06_top (
  input  logic clk_a,
  input  logic rst_a_n,
  input  logic clk_b,
  input  logic rst_b_n,
  input  logic set_req,
  input  logic clr_req,
  input  logic set_hold,
  input  logic clr_hold,
  input  logic en_b,
  output logic req_b,
  output logic hold_b_n,
  output logic early_seen
);
  logic req_a, hold_a;

  always_ff @(posedge clk_a or negedge rst_a_n) begin
    if (!rst_a_n) begin
      req_a  <= 1'b0;
      hold_a <= 1'b0;
    end else begin
      if (set_req)       req_a  <= 1'b1;
      else if (clr_req)  req_a  <= 1'b0;
      if (set_hold)      hold_a <= 1'b1;
      else if (clr_hold) hold_a <= 1'b0;
    end
  end

  req_rx u_rx (
    .clk_b, .rst_b_n, .req_a, .hold_a, .en_b, .req_b, .hold_b_n, .early_seen
  );
endmodule
''')],
   spec='''
   Domain A drives two level signals, `req_a` and `hold_a`. Domain B needs a
   synchronized `req_b`, an active-low `hold_b_n` that is also forced low-active
   (asserted) when `en_b` is low, and an "early" indication for performance counters.
   ''',
   clocks=[('clk_a', '250 MHz', ''), ('clk_b', '400 MHz', 'asynchronous to clk_a')],
   resets=[('rst_a_n', 'low', 'clk_a', ''), ('rst_b_n', 'low', 'clk_b', '')],
   issues=['Fanout from first synchronizer stage', 'Logic between synchronizer stages'],
   doc='''
   ## Issue 1 - First synchronizer stage fans out to functional logic

   - **Where:** `req_s1` (first stage) is used at {{L:req_rx.sv:early_seen <= req_s1 & en_b}}.
   - **JG view:** `sync_chain_fanout` (SYN_DF_FOUT) and `sync_chain_logic` (SYN_DF_SLGC)
     at `u_rx.early_seen`.
   - **Failure:** `req_s1` is the flop that captures the asynchronous edge. It is the
     one **expected** to go metastable. It only gets reliable because of the full
     cycle of settling time before `req_s2` samples it. Using it in logic gives
     metastability a path into `early_seen`. The "early" counter is also not early in
     a meaningful way: it saves one cycle and costs the MTBF.
   - **Fix:** Use `req_s2` (or a later stage) for every consumer. If an early hint is
     really needed, accept the 1-cycle-later version.

   ## Issue 2 - Combinational logic between synchronizer stages

   - **Where:** {{L:req_rx.sv:hold_s2 <= ~hold_s1 \| ~en_b}}.
   - **JG view:** `sync_chain_logic` (SYN_DF_SLGC) at `u_rx.hold_s2`.
   - **Failure:** The inverter and OR gate eat into the settling window of stage 1
     (MTBF falls exponentially with lost slack). Also, `en_b` gating inside the chain
     means stage 2 can capture a metastable stage-1 value that was "combined" with
     logic. Synthesis may also restructure or retime the chain, because it no
     longer looks like a sync cell and cannot be `dont_touch`ed as one.
   - **Fix:** Keep a clean 2FF chain, then do the inversion and gating **after** it:

   ```systemverilog
   cdc_sync_2ff u_hold (.clk_dst(clk_b), .rst_dst_n(rst_b_n), .d_async(hold_a), .q_sync(hold_sync));
   assign hold_b_n = ~hold_sync | ~en_b;   // or register it
   ```
   ''')

# ---------------------------------------------------------------------------
ex(7, 'Error flag sent to a safety monitor',
   files=[('err_collect.sv', r'''
module err_collect (
  input  logic clk_src,
  input  logic rst_src_n,
  input  logic ecc_err,
  input  logic parity_err,
  output logic ecc_flag,
  output logic parity_flag
);
  always_ff @(posedge clk_src or negedge rst_src_n) begin
    if (!rst_src_n) begin
      ecc_flag    <= 1'b0;
      parity_flag <= 1'b0;
    end else begin
      if (ecc_err)    ecc_flag    <= 1'b1;
      if (parity_err) parity_flag <= 1'b1;
    end
  end
endmodule
'''), ('mixed_edge_sync.sv', r'''
// Two-stage synchronizer, stage 2 on the opposite edge to reduce latency.
module mixed_edge_sync (
  input  logic clk,
  input  logic rst_n,
  input  logic d,
  output logic q
);
  logic s1;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) s1 <= 1'b0;
    else        s1 <= d;
  end
  always_ff @(negedge clk or negedge rst_n) begin
    if (!rst_n) q <= 1'b0;
    else        q <= s1;
  end
endmodule
'''), ('ex07_top.sv', r'''
module ex07_top (
  input  logic clk_src,
  input  logic rst_src_n,
  input  logic clk_mon,
  input  logic rst_mon_n,
  input  logic ecc_err,
  input  logic parity_err,
  output logic safe_state_req,
  output logic parity_alarm
);
  logic ecc_flag, parity_flag;
  logic ecc_flag_mon, parity_flag_mon;

  err_collect u_err (
    .clk_src, .rst_src_n, .ecc_err, .parity_err, .ecc_flag, .parity_flag
  );

  cdc_sync_2ff u_sync_ecc (
    .clk_dst  (clk_src),
    .rst_dst_n(rst_src_n),
    .d_async  (ecc_flag),
    .q_sync   (ecc_flag_mon)
  );

  mixed_edge_sync u_sync_par (
    .clk  (clk_mon),
    .rst_n(rst_mon_n),
    .d    (parity_flag),
    .q    (parity_flag_mon)
  );

  always_ff @(posedge clk_mon or negedge rst_mon_n) begin
    if (!rst_mon_n) begin
      safe_state_req <= 1'b0;
      parity_alarm   <= 1'b0;
    end else begin
      safe_state_req <= ecc_flag_mon;
      parity_alarm   <= parity_flag_mon;
    end
  end
endmodule
''')],
   spec='''
   A functional block collects sticky ECC and parity error flags. An independent
   safety monitor on its own clock must see both flags and raise `safe_state_req`
   or `parity_alarm`.
   ''',
   clocks=[('clk_src', '1 GHz', 'functional clock'),
           ('clk_mon', '100 MHz', 'safety-monitor clock, independent oscillator')],
   resets=[('rst_src_n', 'low', 'clk_src', ''), ('rst_mon_n', 'low', 'clk_mon', '')],
   lib=['sync'],
   issues=['Synchronizer clocked by the source clock', 'Mixed-edge synchronizer (half-cycle MTBF)'],
   doc='''
   ## Issue 1 - Synchronizer instantiated on the wrong clock

   - **Where:** {{L:ex07_top.sv:\.clk_dst  \(clk_src\)}} and {{L:ex07_top.sv:\.rst_dst_n\(rst_src_n\)}}.
     The "synchronizer" runs in the **source** domain, so `ecc_flag_mon` is still a clk_src
     signal. It is then sampled raw by clk_mon at {{L:ex07_top.sv:safe_state_req <= ecc_flag_mon}}.
   - **JG view:** `no_scheme` from `u_sync_ecc.sync_q[1]` (clk_src) to `safe_state_req`
     (clk_mon). The "sync" cell is just two extra delay flops in clk_src.
   - **Failure:** Same as a missing synchronizer, but it is **hidden** behind a module
     named "sync". Code review might wave it through. Only a structural CDC tool or a
     careful port-connection check catches it.
   - **Fix:** `.clk_dst(clk_mon), .rst_dst_n(rst_mon_n)`.

   ## Issue 2 - Mixed-edge (posedge -> negedge) synchronizer

   - **Where:** {{L:mixed_edge_sync.sv:always_ff @\(negedge clk}}.
   - **JG view:** `same_clock_phase` (SYN_DF_CKPH) at `u_sync_par.q`. The synchronizer
     flops do not use the same clock edge. (Other tools or rule settings may accept it, so
     reviewers must know this one.)
   - **Failure:** Stage 1 only has **half a period** (5 ns here, minus setup) to resolve
     before stage 2 samples it. MTBF grows as `e^(t_resolve/tau)`, so halving t_resolve
     can cut MTBF by orders of magnitude. For a safety monitor that is unacceptable.
   - **Fix:** Use posedge on both stages (`cdc_sync_2ff`). If latency matters, raise
     the monitor clock, not the risk.
   ''')

# ---------------------------------------------------------------------------
ex(8, 'Mode enable for a high-speed serializer',
   files=[('ex08_top.sv', r'''
module ex08_top (
  input  logic       clk_cfg,
  input  logic       rst_cfg_n,
  input  logic       clk_ser,
  input  logic       rst_ser_n,
  input  logic       clk_lp,
  input  logic       rst_lp_n,
  input  logic       set_en,
  input  logic       clr_en,
  input  logic [7:0] par_data,
  output logic       ser_active,
  output logic [7:0] ser_q,
  output logic       lp_wake
);
  // ---------------- config domain ----------------
  logic ser_en;
  always_ff @(posedge clk_cfg or negedge rst_cfg_n) begin
    if (!rst_cfg_n)  ser_en <= 1'b0;
    else if (set_en) ser_en <= 1'b1;
    else if (clr_en) ser_en <= 1'b0;
  end

  // ---------------- serializer domain (fast: 3 stages) ----------------
  logic ser_en_s;
  cdc_sync_2ff #(.STAGES(3)) u_sync_ser (
    .clk_dst  (clk_ser),
    .rst_dst_n(rst_ser_n),
    .d_async  (ser_en),
    .q_sync   (ser_en_s)
  );

  always_ff @(posedge clk_ser or negedge rst_ser_n) begin
    if (!rst_ser_n) begin
      ser_active <= 1'b0;
      ser_q      <= '0;
    end else begin
      ser_active <= ser_en_s;
      if (ser_en_s) ser_q <= par_data;
    end
  end

  // ---------------- low-power domain (2 stages) ----------------
  logic ser_en_lp;
  cdc_sync_2ff #(.STAGES(2)) u_sync_lp (
    .clk_dst  (clk_lp),
    .rst_dst_n(rst_lp_n),
    .d_async  (ser_en),
    .q_sync   (ser_en_lp)
  );

  always_ff @(posedge clk_lp or negedge rst_lp_n) begin
    if (!rst_lp_n) lp_wake <= 1'b0;
    else           lp_wake <= ser_en_lp;
  end
endmodule
''')],
   spec='''
   A config register bit `ser_en` enables a serializer and also wakes a low-power
   domain. The serializer and low-power logic only need the enable "eventually";
   a few cycles of latency are fine. `par_data` is a primary input already in
   the `clk_ser` domain.
   ''',
   clocks=[('clk_cfg', '100 MHz', ''), ('clk_ser', '1.25 GHz', 'asynchronous'),
           ('clk_lp', '32.768 kHz', 'asynchronous')],
   resets=[('rst_cfg_n', 'low', 'clk_cfg', ''), ('rst_ser_n', 'low', 'clk_ser', ''),
           ('rst_lp_n', 'low', 'clk_lp', '')],
   lib=['sync'],
   clean=True,
   issues=['CLEAN: correct 2FF/3FF level synchronizers'],
   constraints_extra='''
   # par_data is a primary input already in the clk_ser domain
   check_cdc -clock_domain -port {par_data} -clock_signal clk_ser
   ''',
   doc='''
   ## Why this is clean

   - `ser_en` comes **directly from a flop** ({{L:ex08_top.sv:else if \(set_en\) ser_en}}),
     with no combinational logic in front of the synchronizers.
   - It is a **level** that changes rarely, so the destination always sees it.
   - Each destination has its **own** synchronizer, clocked by the destination clock
     and reset by the destination reset.
   - The 1.25 GHz domain uses **3 stages** ({{L:ex08_top.sv:STAGES\(3\)}}), the usual
     rule when the destination clock is very fast and the period leaves little resolution time.
   - Nothing reads the first stage. All logic uses `q_sync`.
   - Synchronizing one source into two *different* domains is fine. Divergence is only
     a problem when two synchronized copies end up **in the same domain** and are
     combined (see ex13).

   ## Points to discuss

   - JG may report an **info/warning** about the same source going to 2 destination
     domains. Explain why that is safe.
   - If `par_data` is left unconstrained, JG reports it as an unclocked input.
     That is a constraint issue, not a design bug (fixed in the reference constraints
     with `check_cdc -clock_domain -port`).
   ''')
