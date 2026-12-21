from gen_common import ex

# Common async FIFO skeleton; each variant patches parts of it.
FIFO_MEM = r'''
module fifo_mem #(parameter int DW = 16, parameter int AW = 3) (
  input  logic          wclk,
  input  logic          we,
  input  logic [AW-1:0] waddr,
  input  logic [DW-1:0] wdata,
  input  logic [AW-1:0] raddr,
  output logic [DW-1:0] rdata
);
  logic [DW-1:0] mem [2**AW];
  always_ff @(posedge wclk) if (we) mem[waddr] <= wdata;
  assign rdata = mem[raddr];
endmodule
'''

def top(n):
    return rf'''
module ex{n:02d}_top (
  input  logic        wclk,
  input  logic        wrst_n,
  input  logic        rclk,
  input  logic        rrst_n,
  input  logic        winc,
  input  logic [15:0] wdata,
  output logic        wfull,
  input  logic        rinc,
  output logic [15:0] rdata,
  output logic        rempty
);
  async_fifo #(.DW(16), .AW(3)) u_fifo (
    .wclk, .wrst_n, .winc, .wdata, .wfull,
    .rclk, .rrst_n, .rinc, .rdata, .rempty
  );
endmodule
'''

FIFO_PORTS = r'''
module async_fifo #(parameter int DW = 16, parameter int AW = 3) (
  input  logic          wclk,
  input  logic          wrst_n,
  input  logic          winc,
  input  logic [DW-1:0] wdata,
  output logic          wfull,
  input  logic          rclk,
  input  logic          rrst_n,
  input  logic          rinc,
  output logic [DW-1:0] rdata,
  output logic          rempty
);
'''

FIFO_SPEC = '''
An 8-entry, 16-bit asynchronous FIFO (classic Cummings-style architecture) moves
a data stream from `wclk` to `rclk`. The writer obeys `wfull` and the reader obeys
`rempty`. Data must arrive in order, without loss, duplication or corruption,
for **any** frequency ratio.
'''
FIFO_CLK = [('wclk', '300 MHz', 'writer'), ('rclk', '133 MHz', 'reader, asynchronous')]
FIFO_RST = [('wrst_n', 'low', 'wclk', ''), ('rrst_n', 'low', 'rclk', '')]

def fifo_constr(wptr, rptr):
    return f'''
    # FIFO ports belong to their side of the FIFO
    check_cdc -clock_domain -port {{winc wdata wfull}} -clock_signal wclk
    check_cdc -clock_domain -port {{rinc rdata rempty}} -clock_signal rclk
    # Declare the FIFO so JG checks it as a FIFO (memory read path qualified by pointers)
    check_cdc -scheme -add fifo -module async_fifo -map {{{{wfull wfull}} {{rempty rempty}} {{winc winc}} {{rinc rinc}} {{wptr {wptr}}} {{rptr {rptr}}} {{wdata wdata}} {{rdata rdata}}}}
    # Spec: writer obeys wfull, reader obeys rempty (needed for PROTO=1)
    assume -env -name no_push_full {{@(posedge wclk) wfull |-> !winc}}
    assume -env -name no_pop_empty {{@(posedge rclk) rempty |-> !rinc}}
    # FIFO storage has no reset by design (data, not control)
    check_cdc -check -rule -set {{{{ignore_non_resettable_flop true}}}}
    '''

# ---------------------------------------------------------------------------
ex(23, 'Asynchronous FIFO (variant A)',
   files=[('fifo_mem.sv', FIFO_MEM), ('async_fifo.sv', FIFO_PORTS + r'''
  localparam int PW = AW + 1;

  logic [PW-1:0] wbin, wgray, wbin_nxt, wgray_nxt, rgray_w;
  logic [PW-1:0] rbin, rgray, rbin_nxt, rgray_nxt, wgray_r;

  // ---------------- write side ----------------

  assign wbin_nxt  = wbin + {{(PW-1){1'b0}}, (winc & ~wfull)};
  assign wgray_nxt = wbin_nxt ^ (wbin_nxt >> 1);

  always_ff @(posedge wclk or negedge wrst_n) begin
    if (!wrst_n) begin
      wbin  <= '0;
      wgray <= '0;
      wfull <= 1'b0;
    end else begin
      wbin  <= wbin_nxt;
      wgray <= wgray_nxt;
      wfull <= (wgray_nxt == {~rgray_w[PW-1:PW-2], rgray_w[PW-3:0]});
    end
  end

  cdc_sync_2ff #(.WIDTH(PW)) u_sync_r2w (
    .clk_dst(wclk), .rst_dst_n(wrst_n), .d_async(rgray), .q_sync(rgray_w)
  );

  // ---------------- read side ----------------

  assign rbin_nxt  = rbin + {{(PW-1){1'b0}}, (rinc & ~rempty)};
  assign rgray_nxt = rbin_nxt ^ (rbin_nxt >> 1);

  always_ff @(posedge rclk or negedge rrst_n) begin
    if (!rrst_n) begin
      rbin   <= '0;
      rgray  <= '0;
      rempty <= 1'b1;
    end else begin
      rbin   <= rbin_nxt;
      rgray  <= rgray_nxt;
      rempty <= (rgray_nxt == wgray_r);
    end
  end

  cdc_sync_2ff #(.WIDTH(PW)) u_sync_w2r (
    .clk_dst(rclk), .rst_dst_n(rrst_n), .d_async(wgray), .q_sync(wgray_r)
  );

  // ---------------- storage ----------------
  fifo_mem #(.DW(DW), .AW(AW)) u_mem (
    .wclk, .we(winc & ~wfull), .waddr(wbin[AW-1:0]), .wdata,
    .raddr(rbin[AW-1:0]), .rdata
  );
endmodule
'''), ('ex23_top.sv', top(23))],
   spec=FIFO_SPEC, clocks=FIFO_CLK, resets=FIFO_RST, lib=['sync'], clean=True,
   constraints_extra=fifo_constr('wgray', 'rgray'),
   issues=['CLEAN: Gray-pointer async FIFO'],
   doc='''
   ## Why this is clean

   - Pointers are **registered Gray code** ({{L:async_fifo.sv:wgray <= wgray_nxt}},
     {{L:async_fifo.sv:rgray  <= rgray_nxt}}), so exactly one bit changes per increment and
     the crossing starts at a flop.
   - Each pointer is synchronized into the **opposite** domain with a 2FF bus sync.
   - `wfull` is computed in wclk from the local pointer and the **synchronized** read
     pointer. `rempty` is computed in rclk from the local pointer and the synchronized
     write pointer. Both are **pessimistic**: a stale remote pointer can only make the
     FIFO look fuller or emptier than it is, never the other way round. So nothing
     overflows or underflows.
   - The memory is written in wclk. The read data path (`mem[raddr]`) crosses to rclk
     **combinationally**, but the entry being read was written >= 2 rclk cycles before
     `rempty` de-asserted for it, so it is stable. This is a "qualified" data crossing.
   - The extra MSB (AW+1 bits) tells full from empty.

   ## Expected tool behaviour

   - **With only clocks/resets constrained**, JG 2019.12 does **not** infer the FIFO and
     reports `unclocked_signal` + `no_scheme` on `rdata`, `convergence_check` on
     `wfull`/`rempty`, and many `different_reset` (RDC) on the un-reset memory.
     The trainee must explain each one, not waive them blindly.
   - The reference constraints fix this properly: output ports assigned to their
     domains, the FIFO declared (`check_cdc -scheme -add fifo -module async_fifo ...`),
     and `ignore_non_resettable_flop` because memory has no reset by design. Result:
     **0 structural violations**.
   - `PROTO=1` (with the assumptions "no push when full / no pop when empty"): the
     `wptr_stable`/`rptr_stable` checks fail. They require the pointer to stay stable for
     N destination cycles, which a pointer moving at 300 MHz can't do for a 133 MHz
     reader. That is exactly why the pointers are Gray-coded: a skipped value is harmless.
     Justified waiver.
   - Compare with ex24 (binary pointers), ex25 (unsynchronized pointer) and ex26
     (memory read on the wrong clock).
   ''')

# ---------------------------------------------------------------------------
ex(24, 'Asynchronous FIFO (variant B)',
   files=[('fifo_mem.sv', FIFO_MEM), ('async_fifo.sv', FIFO_PORTS + r'''
  localparam int PW = AW + 1;

  logic [PW-1:0] wptr, wptr_nxt, rptr_w;
  logic [PW-1:0] rptr, rptr_nxt, wptr_r;

  // ---------------- write side ----------------

  assign wptr_nxt = wptr + {{(PW-1){1'b0}}, (winc & ~wfull)};

  always_ff @(posedge wclk or negedge wrst_n) begin
    if (!wrst_n) begin
      wptr  <= '0;
      wfull <= 1'b0;
    end else begin
      wptr  <= wptr_nxt;
      wfull <= (wptr_nxt[AW-1:0] == rptr_w[AW-1:0]) && (wptr_nxt[AW] != rptr_w[AW]);
    end
  end

  cdc_sync_2ff #(.WIDTH(PW)) u_sync_r2w (
    .clk_dst(wclk), .rst_dst_n(wrst_n), .d_async(rptr), .q_sync(rptr_w)
  );

  // ---------------- read side ----------------

  assign rptr_nxt = rptr + {{(PW-1){1'b0}}, (rinc & ~rempty)};

  always_ff @(posedge rclk or negedge rrst_n) begin
    if (!rrst_n) begin
      rptr   <= '0;
      rempty <= 1'b1;
    end else begin
      rptr   <= rptr_nxt;
      rempty <= (rptr_nxt == wptr_r);
    end
  end

  cdc_sync_2ff #(.WIDTH(PW)) u_sync_w2r (
    .clk_dst(rclk), .rst_dst_n(rrst_n), .d_async(wptr), .q_sync(wptr_r)
  );

  // ---------------- storage ----------------
  fifo_mem #(.DW(DW), .AW(AW)) u_mem (
    .wclk, .we(winc & ~wfull), .waddr(wptr[AW-1:0]), .wdata,
    .raddr(rptr[AW-1:0]), .rdata
  );
endmodule
'''), ('ex24_top.sv', top(24))],
   spec=FIFO_SPEC, clocks=FIFO_CLK, resets=FIFO_RST, lib=['sync'],
   constraints_extra=fifo_constr('wptr', 'rptr'),
   issues=['Binary pointers synchronized as a bus'],
   doc='''
   ## Issue 1 - Binary FIFO pointers synchronized bit-by-bit

   - **Where:** `wptr`/`rptr` are plain **binary** counters
     ({{L:async_fifo.sv:wptr  <= wptr_nxt}}) synchronized with per-bit 2FFs at
     {{L:async_fifo.sv:u_sync_w2r}} and {{L:async_fifo.sv:u_sync_r2w}}.
   - **JG view:** A trap. With the FIFO declared (as in ex23), the **structural run is
     clean**. The bug only shows with `PROTO=1`: `wptr_gray_coded` (WPT_NO_GRAY) and
     `rptr_gray_coded` (RPT_NO_GRAY) get counterexamples. Without the FIFO declaration,
     the protocol run reports `bus_gray_coded` (BUS_NO_GRAY) on both pointer synchronizers.
     **Lesson:** declaring a scheme is a claim, so prove it with the protocol checks.
   - **Failure:** The write pointer going 0111 -> 1000 changes all 4 bits. The read side
     can capture 1111 for a cycle, which says "7 more entries are present" when only 1
     is. `rempty` de-asserts and the reader pops **garbage** entries that were never
     written. In the other direction a bad `rptr_w` causes `wfull` to de-assert falsely,
     and the writer **overwrites** unread data.
   - **Fix:** Gray-code the pointers in the source domain (registered), synchronize the
     Gray values, and compare in Gray (see ex23).
   ''')

# ---------------------------------------------------------------------------
ex(25, 'Asynchronous FIFO (variant C)',
   files=[('fifo_mem.sv', FIFO_MEM), ('async_fifo.sv', FIFO_PORTS + r'''
  localparam int PW = AW + 1;

  logic [PW-1:0] wbin, wgray, wbin_nxt, wgray_nxt;
  logic [PW-1:0] rbin, rgray, rbin_nxt, rgray_nxt;
  logic [PW-1:0] wgray_r;

  // ---------------- write side ----------------
  assign wbin_nxt  = wbin + {{(PW-1){1'b0}}, (winc & ~wfull)};
  assign wgray_nxt = wbin_nxt ^ (wbin_nxt >> 1);

  always_ff @(posedge wclk or negedge wrst_n) begin
    if (!wrst_n) begin
      wbin  <= '0;
      wgray <= '0;
    end else begin
      wbin  <= wbin_nxt;
      wgray <= wgray_nxt;
    end
  end

  // Full when the write pointer has lapped the read pointer.
  assign wfull = (wgray == {~rgray[PW-1:PW-2], rgray[PW-3:0]});

  // ---------------- read side ----------------
  assign rbin_nxt  = rbin + {{(PW-1){1'b0}}, (rinc & ~rempty)};
  assign rgray_nxt = rbin_nxt ^ (rbin_nxt >> 1);

  always_ff @(posedge rclk or negedge rrst_n) begin
    if (!rrst_n) begin
      rbin   <= '0;
      rgray  <= '0;
      rempty <= 1'b1;
    end else begin
      rbin   <= rbin_nxt;
      rgray  <= rgray_nxt;
      rempty <= (rgray_nxt == wgray_r);
    end
  end

  cdc_sync_2ff #(.WIDTH(PW)) u_sync_w2r (
    .clk_dst(rclk), .rst_dst_n(rrst_n), .d_async(wgray), .q_sync(wgray_r)
  );

  // ---------------- storage ----------------
  fifo_mem #(.DW(DW), .AW(AW)) u_mem (
    .wclk, .we(winc & ~wfull), .waddr(wbin[AW-1:0]), .wdata,
    .raddr(rbin[AW-1:0]), .rdata
  );
endmodule
'''), ('ex25_top.sv', top(25))],
   spec=FIFO_SPEC, clocks=FIFO_CLK, resets=FIFO_RST, lib=['sync'],
   constraints_extra=fifo_constr('wgray', 'rgray'),
   issues=['Full flag computed from unsynchronized read pointer'],
   doc='''
   ## Issue 1 - `wfull` uses the raw read pointer from the read domain

   - **Where:** {{L:async_fifo.sv:assign wfull = \(wgray ==}}. `rgray` is an rclk register
     used directly in wclk logic. There is no `u_sync_r2w`. On top of that, `wfull` is
     **combinational**, and it drives the memory write enable
     ({{L:async_fifo.sv:\.we\(winc & ~wfull\)}}) and the pointer increment.
   - **JG view:** `no_scheme` (CDC_NO_SYNC), `cdc_pair_logic` and `convergence_check` at
     `wfull`. Without the reference constraints, JG reports the same raw pointer reaching
     `wbin`, `wgray` and every memory word.
   - **Failure:** When `rgray` changes near a wclk edge, the comparator output is
     metastable or glitchy. The write-enable and the pointer increment can then resolve
     **differently**: data is written but the pointer doesn't advance (data is overwritten
     next cycle), or the pointer advances without a write (the reader gets a stale entry).
     Each of these corrupts the stream silently.
   - **Fix:** Add the missing 2FF bus synchronizer for `rgray` into wclk and compute
     `wfull` from `rgray_w`, ideally as a registered flag computed from `wgray_nxt`, as in ex23.
   ''')

# ---------------------------------------------------------------------------
ex(26, 'Asynchronous FIFO (variant D)',
   files=[('fifo_mem.sv', r'''
module fifo_mem #(parameter int DW = 16, parameter int AW = 3) (
  input  logic          wclk,
  input  logic          we,
  input  logic [AW-1:0] waddr,
  input  logic [DW-1:0] wdata,
  input  logic [AW-1:0] raddr,
  output logic [DW-1:0] rdata
);
  logic [DW-1:0] mem [2**AW];
  always_ff @(posedge wclk) begin
    if (we) mem[waddr] <= wdata;
    rdata <= mem[raddr];          // registered read for timing
  end
endmodule
'''), ('async_fifo.sv', FIFO_PORTS + r'''
  localparam int PW = AW + 1;

  logic [PW-1:0] wbin, wgray, wbin_nxt, wgray_nxt, rgray_w;
  logic [PW-1:0] rbin, rgray, rbin_nxt, rgray_nxt, wgray_r;
  logic [DW-1:0] mem_rdata;

  // ---------------- write side ----------------
  assign wbin_nxt  = wbin + {{(PW-1){1'b0}}, (winc & ~wfull)};
  assign wgray_nxt = wbin_nxt ^ (wbin_nxt >> 1);

  always_ff @(posedge wclk or negedge wrst_n) begin
    if (!wrst_n) begin
      wbin  <= '0;
      wgray <= '0;
      wfull <= 1'b0;
    end else begin
      wbin  <= wbin_nxt;
      wgray <= wgray_nxt;
      wfull <= (wgray_nxt == {~rgray_w[PW-1:PW-2], rgray_w[PW-3:0]});
    end
  end

  cdc_sync_2ff #(.WIDTH(PW)) u_sync_r2w (
    .clk_dst(wclk), .rst_dst_n(wrst_n), .d_async(rgray), .q_sync(rgray_w)
  );

  // ---------------- read side ----------------
  assign rbin_nxt  = rbin + {{(PW-1){1'b0}}, (rinc & ~rempty)};
  assign rgray_nxt = rbin_nxt ^ (rbin_nxt >> 1);

  always_ff @(posedge rclk or negedge rrst_n) begin
    if (!rrst_n) begin
      rbin   <= '0;
      rgray  <= '0;
      rempty <= 1'b1;
    end else begin
      rbin   <= rbin_nxt;
      rgray  <= rgray_nxt;
      rempty <= (rgray_nxt == wgray_r);
    end
  end

  cdc_sync_2ff #(.WIDTH(PW)) u_sync_w2r (
    .clk_dst(rclk), .rst_dst_n(rrst_n), .d_async(wgray), .q_sync(wgray_r)
  );

  // ---------------- storage ----------------
  fifo_mem #(.DW(DW), .AW(AW)) u_mem (
    .wclk, .we(winc & ~wfull), .waddr(wbin[AW-1:0]), .wdata,
    .raddr(rbin_nxt[AW-1:0]), .rdata(mem_rdata)
  );

  assign rdata = mem_rdata;
endmodule
'''), ('ex26_top.sv', top(26))],
   spec=FIFO_SPEC + '\nThe memory read port is registered (1-cycle read latency hidden by prefetch).\n',
   clocks=FIFO_CLK, resets=FIFO_RST, lib=['sync'],
   constraints_extra=fifo_constr('wgray', 'rgray'),
   issues=['Read port of FIFO memory clocked by write clock', 'Read address (rclk) used in wclk'],
   doc='''
   Pointer logic here is textbook-correct. The bug is in the **memory** wrapper, which
   reviewers often skip.

   ## Issue 1 - Registered read port clocked by the **write** clock

   - **Where:** {{L:fifo_mem.sv:rdata <= mem\[raddr\]}} sits inside `always_ff @(posedge wclk)`.
     `rdata` is therefore a **wclk** register that drives the rclk reader output
     with no synchronization.
   - **JG view:** `no_scheme` (CDC_NO_SYNC) at `u_fifo.u_mem.rdata`.

   ## Issue 2 - Read address from rclk sampled in wclk

   - **Where:** {{L:async_fifo.sv:\.raddr\(rbin_nxt}}. `rbin_nxt` is combinational rclk
     logic feeding the wclk read register.
   - **JG view:** Only a **Warning**, `cdc_pair_fanout` on `rinc`: an rclk input fans out
     (through `rbin_nxt`) into the wclk read register. Without the reference
     constraints, JG also reports `no_scheme`/`sync_chain_logic` on `rbin`/`rgray`.
   - **Failure (both):** The read data is captured on wclk edges from an address that
     changes on rclk edges. Multi-bit address bits are caught mid-transition, so a random
     entry is read. The result is then handed to the rclk reader with no sync.
     Data is corrupt or duplicated even though full/empty are correct.
   - **Fix:** Clock the registered read port with **rclk** (two-port RAM: write port
     on wclk, read port on rclk), driven by `rbin_nxt` in rclk. Or keep the
     combinational read of ex23 and register `rdata` in rclk.
   ''')
