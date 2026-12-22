import re
from gen_common import ex, ROOT

# ---------------------------------------------------------------------------
ex(35, 'Boot-time configuration of a filter datapath',
   files=[('ex35_top.sv', r'''
module ex35_top (
  input  logic        clk_cfg,
  input  logic        rst_cfg_n,
  input  logic        clk_dp,
  input  logic        rst_dp_n,
  input  logic        wr,
  input  logic [1:0]  addr,
  input  logic [15:0] wdata,
  input  logic        in_valid,
  input  logic [15:0] in_data,
  output logic        out_valid,
  output logic [15:0] out_data
);
  // ---------------- config domain ----------------
  logic        dp_enable;
  logic [15:0] cfg_offset;
  logic [3:0]  cfg_shift;

  always_ff @(posedge clk_cfg or negedge rst_cfg_n) begin
    if (!rst_cfg_n) begin
      dp_enable  <= 1'b0;
      cfg_offset <= '0;
      cfg_shift  <= '0;
    end else if (wr) begin
      case (addr)
        2'd0: dp_enable <= wdata[0];
        // Offset/shift may only be written while dp_enable == 0
        2'd1: if (!dp_enable) cfg_offset <= wdata;
        2'd2: if (!dp_enable) cfg_shift  <= wdata[3:0];
        default: ;
      endcase
    end
  end

  // ---------------- datapath domain ----------------
  logic dp_enable_s;
  cdc_sync_2ff u_sync_en (
    .clk_dst(clk_dp), .rst_dst_n(rst_dp_n), .d_async(dp_enable), .q_sync(dp_enable_s)
  );

  always_ff @(posedge clk_dp or negedge rst_dp_n) begin
    if (!rst_dp_n) begin
      out_valid <= 1'b0;
      out_data  <= '0;
    end else begin
      out_valid <= in_valid & dp_enable_s;
      if (in_valid & dp_enable_s)
        out_data <= (in_data >>> cfg_shift) + cfg_offset;
    end
  end
endmodule
''')],
   spec='''
   Firmware configures `cfg_offset` and `cfg_shift` and **then** sets `dp_enable`.
   The hardware itself blocks writes to offset/shift while `dp_enable` is 1. To change
   the configuration, firmware clears `dp_enable`, waits at least 1 us, reprograms,
   and sets it again. `in_valid`/`in_data` are primary inputs in `clk_dp`.
   ''',
   clocks=[('clk_cfg', '100 MHz', ''), ('clk_dp', '600 MHz', 'asynchronous')],
   resets=[('rst_cfg_n', 'low', 'clk_cfg', ''), ('rst_dp_n', 'low', 'clk_dp', '')],
   lib=['sync'], clean=True,
   issues=['CLEAN with constraint: quasi-static config registers'],
   constraints_extra='''
   check_cdc -clock_domain -port {in_valid in_data} -clock_signal clk_dp
   # cfg_offset / cfg_shift only change while dp_enable == 0 (hardware-enforced)
   check_cdc -signal_config -add_static {cfg_offset cfg_shift}
   ''',
   doc='''
   ## Why this is clean

   - `cfg_offset`/`cfg_shift` cross with **no synchronizer**, but they can only change
     while `dp_enable == 0` ({{L:ex35_top.sv:2'd1: if \(!dp_enable\) cfg_offset}}), and the
     datapath only uses them while the **synchronized** enable is 1
     ({{L:ex35_top.sv:out_data <= \(in_data >>> cfg_shift\)}}).
   - Disable -> reprogram -> enable: by the time `dp_enable_s` rises (2+ clk_dp cycles after
     `dp_enable`), the config values have been stable for a long time. They are
     **quasi-static**.
   - The guarantee is **enforced in hardware** (writes are blocked while enabled), not
     just written in a software manual. That makes the static declaration defensible.

   ## Expected tool behaviour

   - **Without** the static declaration, JG reports `no_scheme` on `cfg_offset[*]` and
     `cfg_shift[*]` -> `out_data` (and probably convergence). That is the expected first
     result for the trainee.
   - The right response is **not** a blanket waiver, but:
     `check_cdc -signal_config -add_static {cfg_offset cfg_shift}` (or with `-condition`),
     followed by `check_cdc -signal_config -prove` to formally confirm that the values
     cannot change while the consumer is enabled.
   - Discussion: what if a later revision removes the `if (!dp_enable)` guards
     "because firmware never does that anyway"? (Answer: then this becomes ex02.)
   ''')

# ---------------------------------------------------------------------------
ex(36, 'Three-domain job pipeline',
   files=[('blk_a.sv', r'''
module blk_a (
  input  logic clk_a,
  input  logic rst_a_n,
  input  logic submit,
  input  logic retire,
  output logic job_req
);
  always_ff @(posedge clk_a or negedge rst_a_n) begin
    if (!rst_a_n)    job_req <= 1'b0;
    else if (submit) job_req <= 1'b1;
    else if (retire) job_req <= 1'b0;
  end
endmodule
'''), ('blk_b.sv', r'''
module blk_b (
  input  logic clk_b,
  input  logic rst_b_n,
  input  logic job_req_async,     // from blk_a
  input  logic b_ready_set,
  input  logic b_ready_clr,
  input  logic b_fault,
  output logic start_c,           // to blk_c
  output logic stat_sync          // to blk_c
);
  logic job_req_b, b_ready, b_err;

  cdc_sync_2ff u_sync_req (
    .clk_dst(clk_b), .rst_dst_n(rst_b_n), .d_async(job_req_async), .q_sync(job_req_b)
  );

  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) begin
      b_ready <= 1'b0;
      b_err   <= 1'b0;
    end else begin
      if (b_ready_set)      b_ready <= 1'b1;
      else if (b_ready_clr) b_ready <= 1'b0;
      if (b_fault)          b_err   <= 1'b1;
    end
  end

  assign start_c   = job_req_b & b_ready;
  assign stat_sync = b_err;
endmodule
'''), ('blk_c.sv', r'''
module blk_c (
  input  logic       clk_c,
  input  logic       rst_c_n,
  input  logic       start_in,
  input  logic       stat_sync,
  output logic [7:0] run_cnt,
  output logic       halted
);
  logic start_c;

  cdc_sync_2ff u_sync_start (
    .clk_dst(clk_c), .rst_dst_n(rst_c_n), .d_async(start_in), .q_sync(start_c)
  );

  always_ff @(posedge clk_c or negedge rst_c_n) begin
    if (!rst_c_n) begin
      run_cnt <= '0;
      halted  <= 1'b0;
    end else begin
      halted <= stat_sync;
      if (start_c && !stat_sync) run_cnt <= run_cnt + 8'd1;
    end
  end
endmodule
'''), ('ex36_top.sv', r'''
module ex36_top (
  input  logic       clk_a,
  input  logic       rst_a_n,
  input  logic       clk_b,
  input  logic       rst_b_n,
  input  logic       clk_c,
  input  logic       rst_c_n,
  input  logic       submit,
  input  logic       retire,
  input  logic       b_ready_set,
  input  logic       b_ready_clr,
  input  logic       b_fault,
  output logic [7:0] run_cnt,
  output logic       halted
);
  logic job_req, start_c, stat_b;

  blk_a u_a (.clk_a, .rst_a_n, .submit, .retire, .job_req);

  blk_b u_b (
    .clk_b, .rst_b_n, .job_req_async(job_req),
    .b_ready_set, .b_ready_clr, .b_fault,
    .start_c, .stat_sync(stat_b)
  );

  blk_c u_c (
    .clk_c, .rst_c_n, .start_in(start_c), .stat_sync(stat_b), .run_cnt, .halted
  );
endmodule
''')],
   spec='''
   A job request flows A -> B -> C. Block B forwards the request when it is ready.
   Block C counts cycles while a job is running, and stops if B reports a fault.
   Each block was written by a different engineer and "passed CDC" on its own.
   ''',
   clocks=[('clk_a', '100 MHz', ''), ('clk_b', '233 MHz', 'asynchronous'),
           ('clk_c', '411 MHz', 'asynchronous')],
   resets=[('rst_a_n', 'low', 'clk_a', ''), ('rst_b_n', 'low', 'clk_b', ''),
           ('rst_c_n', 'low', 'clk_c', '')],
   lib=['sync'],
   issues=['Combinational output of B feeds C synchronizer (glitch)',
           'Misleadingly named port carries an unsynchronized signal'],
   doc='''
   The A -> B crossing ({{L:blk_b.sv:u_sync_req}}) is **correct**. Trainees should say so
   explicitly. Both bugs are on the B -> C boundary, and neither is visible from
   inside a single block.

   ## Issue 1 - Combinational logic from domain B drives domain C's synchronizer

   - **Where:** {{L:blk_b.sv:assign start_c   = job_req_b & b_ready}} goes out of B's port,
     into C, and into `u_sync_start` ({{L:blk_c.sv:u_sync_start}}).
   - **JG view:** `glitch_check` (CNV_ST_GLCH) at `u_c.u_sync_start.sync_q[0]`.
   - **Failure:** `job_req_b` and `b_ready` can change in the same clk_b cycle (e.g. job
     retires while ready is set). The AND gate can glitch, and C's asynchronous sampler
     can catch it, producing a phantom `start_c` and a spurious count.
   - **Fix:** Register `start_c` in clk_b inside blk_b (the output port must be a flop).
     Good practice: **every signal leaving a block toward another clock domain is a flop
     output**.

   ## Issue 2 - Port named `stat_sync` carries an unsynchronized clk_b signal

   - **Where:** {{L:blk_b.sv:assign stat_sync = b_err}} is a raw clk_b flop. blk_c trusts
     the name and uses it directly at {{L:blk_c.sv:halted <= stat_sync}} and
     {{L:blk_c.sv:if \(start_c && !stat_sync\)}}.
   - **JG view:** `no_scheme` (CDC_NO_SYNC) + `cdc_pair_fanout` from `u_b.b_err` to
     `u_c.halted` / `u_c.run_cnt`.
   - **Failure:** Metastability into two consumers that may resolve differently
     (`halted=1` but `run_cnt` still incremented).
   - **Fix:** Add a 2FF in blk_c (receiver-side synchronization is the usual convention)
     and rename the port to `stat_async` so the name says what it is.
   - **Process lesson:** Block-level CDC with unconstrained/unclocked ports cannot see
     either bug. Run **top-level** CDC, or give block-level runs correct port-domain
     constraints (`check_cdc -clock_domain -port ...`).
   ''')

# ---------------------------------------------------------------------------
# ex37 capstone: reuse the clean FIFO from ex23 (renamed module)
fifo_src = open(f'{ROOT}/ex23/rtl/async_fifo.sv').read()
fifo_src = '\n'.join(l for l in fifo_src.splitlines() if not l.startswith('//'))
fifo_src = fifo_src.replace('module async_fifo', 'module tx_fifo').replace('fifo_mem', 'tx_fifo_mem')
mem_src = open(f'{ROOT}/ex23/rtl/fifo_mem.sv').read()
mem_src = '\n'.join(l for l in mem_src.splitlines() if not l.startswith('//'))
mem_src = mem_src.replace('module fifo_mem', 'module tx_fifo_mem')

ex(37, 'Mini-SoC UART subsystem (capstone)',
   files=[('tx_fifo_mem.sv', mem_src), ('tx_fifo.sv', fifo_src), ('soc_rst.sv', r'''
module soc_rst (
  input  logic clk_cpu,
  input  logic clk_aon,
  input  logic por_n,
  output logic rst_cpu_n,
  output logic rst_io_n,
  output logic rst_aon_n
);
  cdc_reset_sync u_rs_cpu (.clk(clk_cpu), .rst_async_n(por_n), .rst_sync_n(rst_cpu_n));
  cdc_reset_sync u_rs_io  (.clk(clk_cpu), .rst_async_n(por_n), .rst_sync_n(rst_io_n));
  cdc_reset_sync u_rs_aon (.clk(clk_aon), .rst_async_n(por_n), .rst_sync_n(rst_aon_n));
endmodule
'''), ('cpu_regs.sv', r'''
module cpu_regs (
  input  logic        clk_cpu,
  input  logic        rst_cpu_n,
  input  logic        psel,
  input  logic        penable,
  input  logic        pwrite,
  input  logic [7:0]  paddr,
  input  logic [31:0] pwdata,
  output logic [31:0] prdata,
  // to/from UART
  output logic [15:0] baud_div,
  output logic        fifo_winc,
  output logic [7:0]  fifo_wdata,
  input  logic        fifo_wfull,
  input  logic        tx_done_async,
  // to/from always-on
  output logic        wake_arm,
  input  logic [1:0]  aon_state_async,
  output logic        irq
);
  wire wr = psel & penable &  pwrite;
  wire rd = psel & penable & ~pwrite;

  logic tx_done_q, irq_en;
  logic [1:0] aon_state_c;

  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) begin
      baud_div   <= 16'd26;
      irq_en     <= 1'b0;
      fifo_winc  <= 1'b0;
      fifo_wdata <= '0;
      wake_arm   <= 1'b0;
    end else begin
      fifo_winc <= 1'b0;
      wake_arm  <= 1'b0;
      if (wr) case (paddr)
        8'h00: begin fifo_wdata <= pwdata[7:0]; fifo_winc <= ~fifo_wfull; end
        8'h04: baud_div <= pwdata[15:0];
        8'h08: irq_en   <= pwdata[0];
        8'h0C: wake_arm <= pwdata[0];
        default: ;
      endcase
    end
  end

  // UART "transmit done" status
  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) tx_done_q <= 1'b0;
    else            tx_done_q <= tx_done_async;
  end

  // Always-on state (2-bit encoded: 00 off, 11 arming, 01 armed, 10 woken)
  cdc_sync_2ff #(.WIDTH(2)) u_sync_aon (
    .clk_dst(clk_cpu), .rst_dst_n(rst_cpu_n), .d_async(aon_state_async), .q_sync(aon_state_c)
  );

  always_ff @(posedge clk_cpu or negedge rst_cpu_n) begin
    if (!rst_cpu_n) begin
      irq    <= 1'b0;
      prdata <= '0;
    end else begin
      irq <= irq_en & (tx_done_q | (aon_state_c == 2'b10));
      if (rd) case (paddr)
        8'h10:   prdata <= {29'd0, aon_state_c, tx_done_q};
        default: prdata <= '0;
      endcase
    end
  end
endmodule
'''), ('uart_tx.sv', r'''
module uart_tx (
  input  logic        clk_io,
  input  logic        rst_io_n,
  input  logic [15:0] baud_div,
  input  logic        fifo_rempty,
  input  logic [7:0]  fifo_rdata,
  output logic        fifo_rinc,
  output logic        txd,
  output logic        tx_done
);
  logic [15:0] baud_cnt;
  logic [3:0]  bit_idx;
  logic [9:0]  shreg;
  logic        busy;

  always_ff @(posedge clk_io or negedge rst_io_n) begin
    if (!rst_io_n) begin
      baud_cnt  <= '0;
      bit_idx   <= '0;
      shreg     <= '1;
      busy      <= 1'b0;
      fifo_rinc <= 1'b0;
      tx_done   <= 1'b0;
    end else begin
      fifo_rinc <= 1'b0;
      if (!busy) begin
        if (!fifo_rempty) begin
          shreg     <= {1'b1, fifo_rdata, 1'b0};
          fifo_rinc <= 1'b1;
          busy      <= 1'b1;
          tx_done   <= 1'b0;
          baud_cnt  <= baud_div;
          bit_idx   <= '0;
        end
      end else if (baud_cnt == 0) begin
        baud_cnt <= baud_div;
        shreg    <= {1'b1, shreg[9:1]};
        bit_idx  <= bit_idx + 4'd1;
        if (bit_idx == 4'd9) begin
          busy    <= 1'b0;
          tx_done <= 1'b1;
        end
      end else begin
        baud_cnt <= baud_cnt - 16'd1;
      end
    end
  end

  assign txd = shreg[0];
endmodule
'''), ('aon_wake.sv', r'''
module aon_wake (
  input  logic       clk_aon,
  input  logic       rst_aon_n,
  input  logic       wake_arm_async,
  input  logic       wake_pin,
  output logic [1:0] aon_state
);
  logic arm_s;

  cdc_sync_2ff u_sync_arm (
    .clk_dst(clk_aon), .rst_dst_n(rst_aon_n), .d_async(wake_arm_async), .q_sync(arm_s)
  );

  always_ff @(posedge clk_aon or negedge rst_aon_n) begin
    if (!rst_aon_n) aon_state <= 2'b00;
    else case (aon_state)
      2'b00: if (arm_s)    aon_state <= 2'b11;   // off    -> arming
      2'b11:               aon_state <= 2'b01;   // arming -> armed
      2'b01: if (wake_pin) aon_state <= 2'b10;   // armed  -> woken
      2'b10: if (arm_s)    aon_state <= 2'b11;   // woken  -> arming
      default:             aon_state <= 2'b00;
    endcase
  end
endmodule
'''), ('ex37_top.sv', r'''
module ex37_top (
  input  logic        clk_cpu,
  input  logic        clk_io,
  input  logic        clk_aon,
  input  logic        por_n,
  input  logic        psel,
  input  logic        penable,
  input  logic        pwrite,
  input  logic [7:0]  paddr,
  input  logic [31:0] pwdata,
  output logic [31:0] prdata,
  input  logic        wake_pin,
  output logic        txd,
  output logic        irq
);
  logic        rst_cpu_n, rst_io_n, rst_aon_n;
  logic [15:0] baud_div;
  logic        fifo_winc, fifo_wfull, fifo_rinc, fifo_rempty;
  logic [7:0]  fifo_wdata, fifo_rdata;
  logic        tx_done, wake_arm;
  logic [1:0]  aon_state;

  soc_rst u_rst (.clk_cpu, .clk_aon, .por_n, .rst_cpu_n, .rst_io_n, .rst_aon_n);

  cpu_regs u_regs (
    .clk_cpu, .rst_cpu_n, .psel, .penable, .pwrite, .paddr, .pwdata, .prdata,
    .baud_div, .fifo_winc, .fifo_wdata, .fifo_wfull,
    .tx_done_async(tx_done), .wake_arm, .aon_state_async(aon_state), .irq
  );

  tx_fifo #(.DW(8), .AW(3)) u_fifo (
    .wclk(clk_cpu), .wrst_n(rst_cpu_n), .winc(fifo_winc), .wdata(fifo_wdata), .wfull(fifo_wfull),
    .rclk(clk_io),  .rrst_n(rst_io_n),  .rinc(fifo_rinc), .rdata(fifo_rdata), .rempty(fifo_rempty)
  );

  uart_tx u_tx (
    .clk_io, .rst_io_n, .baud_div, .fifo_rempty, .fifo_rdata, .fifo_rinc, .txd, .tx_done
  );

  aon_wake u_aon (
    .clk_aon, .rst_aon_n, .wake_arm_async(wake_arm), .wake_pin, .aon_state
  );
endmodule
''')],
   spec='''
   A small UART subsystem:

   - **CPU domain:** APB-style registers. 0x00 = TX data (pushes to FIFO), 0x04 = baud
     divisor (may be changed at any time), 0x08 = IRQ enable, 0x0C = arm the wake-up
     logic (write 1), 0x10 = status.
   - **IO domain:** UART transmitter, which pops bytes from an async TX FIFO.
   - **Always-on domain:** wake-up state machine (32 kHz), armed by the CPU, woken by
     `wake_pin`.
   - A single pad reset `por_n` resets everything.

   This is the capstone. Find **all** CDC/RDC issues and also say which crossings are
   correct. `psel/penable/pwrite/paddr/pwdata` are primary inputs in `clk_cpu`.
   `wake_pin` is a primary input in `clk_aon` (already debounced/synchronized).
   ''',
   clocks=[('clk_cpu', '200 MHz', ''), ('clk_io', '48 MHz', 'asynchronous'),
           ('clk_aon', '32.768 kHz', 'asynchronous')],
   resets=[('por_n', 'low', 'async', 'single pad reset')],
   lib=['sync', 'rst'],
   issues=['Multi-bit baud divisor with no sync (cpu->io)',
           'Single-flop sync on tx_done (io->cpu)',
           'IO-domain reset synchronized on CPU clock',
           'Fast->slow pulse lost (wake_arm cpu->aon)',
           'Encoded 2-bit state synced bit-wise (aon->cpu)'],
   constraints_extra='''
   check_cdc -clock_domain -port {psel penable pwrite paddr pwdata} -clock_signal clk_cpu
   check_cdc -clock_domain -port {wake_pin} -clock_signal clk_aon
   check_cdc -scheme -add fifo -module tx_fifo -map {{wfull wfull} {rempty rempty} {winc winc} {rinc rinc} {wptr wgray} {rptr rgray} {wdata wdata} {rdata rdata}}
   check_cdc -check -rule -set {{ignore_non_resettable_flop true}}
   ''',
   doc='''
   ### Correct crossings (trainees should identify these as fine)

   - **TX FIFO** (`u_fifo`, clk_cpu -> clk_io): registered Gray pointers, 2FF syncs, and
     pessimistic full/empty. This is the ex23 design.
   - **CPU and AON resets:** proper per-domain reset synchronizers
     ({{L:soc_rst.sv:u_rs_cpu}}, {{L:soc_rst.sv:u_rs_aon}}).
   - The `wake_arm` *structure* (2FF on a flop output) is fine. Its *protocol* is not
     (issue 4).

   ## Issue 1 - Baud divisor (16 bits) crosses cpu -> io with no synchronization

   - **Where:** `baud_div` written at {{L:cpu_regs.sv:8'h04: baud_div}} is used in clk_io at
     {{L:uart_tx.sv:baud_cnt  <= baud_div}}.
   - **JG:** `no_scheme` + convergence/glitch on `u_tx.baud_cnt`.
   - **Failure:** The spec allows changes at any time, so a half-updated divisor gives a
     wrong bit time and a corrupt UART frame. Not quasi-static.
   - **Fix:** Handshake/MUX-recirculation sync (ex21), or only allow updates when the
     UART is idle **and** make that hardware-enforced (ex35).

   ## Issue 2 - `tx_done` uses a one-flop synchronizer

   - **Where:** {{L:cpu_regs.sv:else            tx_done_q <= tx_done_async}}, then used in
     `irq` and `prdata`.
   - **JG:** `sync_chain_logic` / `sync_chain_fanout` (SYN_DF_*). Compare ex04.
   - **Fix:** 2FF (`cdc_sync_2ff`).

   ## Issue 3 - IO-domain reset synchronizer clocked by `clk_cpu`

   - **Where:** {{L:soc_rst.sv:u_rs_io  \(.clk\(clk_cpu\)}}. `rst_io_n` is released
     synchronously to clk_cpu but resets clk_io flops (UART and the FIFO read side).
   - **JG:** `reset_sync_domain` (RST_RS_SYND) on every clk_io flop (UART and the FIFO
     read side), plus `reset_fanout` from `por_n`.
   - **Failure:** Recovery/removal violations in clk_io. UART/FIFO read-pointer bits leave
     reset in different cycles, so the FIFO read pointer can start at a non-zero Gray
     value and `rempty` de-asserts falsely. Compare ex28 issue 2.
   - **Fix:** `.clk(clk_io)`.

   ## Issue 4 - `wake_arm` is a 1-cycle 200 MHz pulse into a 32 kHz domain

   - **Where:** {{L:cpu_regs.sv:8'h0C: wake_arm}} (cleared the next cycle) into
     {{L:aon_wake.sv:u_sync_arm}}.
   - **JG:** Structurally clean. Run with `PROTO=1`: `data_stable` (CTL_NO_STBL) at
     `u_aon.u_sync_arm.sync_q[1]` gets a counterexample. Compare ex15.
   - **Failure:** A 5 ns pulse sampled every 30.5 us is lost almost every time, so
     arming the wake-up logic "randomly" fails.
   - **Fix:** Make `wake_arm` a level that the CPU sets and the AON domain acknowledges
     (a handshake), or a toggle with the CPU waiting > 3 AON cycles between arms.

   ## Issue 5 - 2-bit encoded AON state synchronized bit-by-bit

   - **Where:** {{L:cpu_regs.sv:cdc_sync_2ff #\(.WIDTH\(2\)\) u_sync_aon}} then decoded at
     {{L:cpu_regs.sv:aon_state_c == 2'b10}}. The state encoding is in
     {{L:aon_wake.sv:off    -> arming}}.
   - **JG:** `convergence_check` (CNV_ST_CONV) at `u_regs.irq`. With `PROTO=1` there is also
     `bus_gray_coded` (BUS_NO_GRAY) on `u_regs.u_sync_aon`.
   - **Failure:** off (00) -> arming (11) changes **both** bits. The two synchronizers
     can resolve one cycle apart, so the CPU can see `10` = "woken" for one cycle.
     If IRQs are enabled, that raises a **spurious wake-up interrupt** every time
     software arms the logic. armed (01) -> woken (10) is also a 2-bit change and can
     show 00/11 transiently in the status register.
   - **Fix:** Choose an encoding where **every legal transition flips one bit**
     (a Gray sequence such as 00 -> 01 -> 11 -> 10 -> back to 11 on re-arm). Declare it with
     `check_cdc -signal_config -add_gray_code {u_aon.aon_state}` and run
     `check_cdc -signal_config -prove` so the tool proves it. Or send just a single
     "woken" level bit.
   ''')
