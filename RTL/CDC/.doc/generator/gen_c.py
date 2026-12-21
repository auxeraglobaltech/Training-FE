from gen_common import ex

# ---------------------------------------------------------------------------
ex(9, 'Operating-mode bus for a codec',
   files=[('ex09_top.sv', r'''
module ex09_top (
  input  logic       clk_ctl,
  input  logic       rst_ctl_n,
  input  logic       clk_codec,
  input  logic       rst_codec_n,
  input  logic       mode_wr,
  input  logic [3:0] mode_wdata,
  output logic [3:0] active_mode,
  output logic       illegal_mode
);
  // ---------------- control domain ----------------
  // Legal modes: 4'b0001 (IDLE), 4'b0010 (RX), 4'b0100 (TX), 4'b1000 (LOOP)
  logic [3:0] mode_ctl;
  always_ff @(posedge clk_ctl or negedge rst_ctl_n) begin
    if (!rst_ctl_n)   mode_ctl <= 4'b0001;
    else if (mode_wr) mode_ctl <= mode_wdata;
  end

  // ---------------- codec domain ----------------
  logic [3:0] mode_codec;
  cdc_sync_2ff #(.WIDTH(4), .RST_VAL(4'b0001)) u_sync_mode (
    .clk_dst  (clk_codec),
    .rst_dst_n(rst_codec_n),
    .d_async  (mode_ctl),
    .q_sync   (mode_codec)
  );

  always_ff @(posedge clk_codec or negedge rst_codec_n) begin
    if (!rst_codec_n) begin
      active_mode  <= 4'b0001;
      illegal_mode <= 1'b0;
    end else begin
      active_mode  <= mode_codec;
      illegal_mode <= !(mode_codec inside {4'b0001, 4'b0010, 4'b0100, 4'b1000});
    end
  end
endmodule
''')],
   spec='''
   Firmware selects one of four one-hot operating modes. The codec must switch
   cleanly from one legal mode to the next. If it ever observes an illegal
   encoding it raises `illegal_mode`, which is treated as a fatal hardware error.
   Firmware may change the mode at any time.
   ''',
   clocks=[('clk_ctl', '100 MHz', ''), ('clk_codec', '147.456 MHz', 'asynchronous')],
   resets=[('rst_ctl_n', 'low', 'clk_ctl', ''), ('rst_codec_n', 'low', 'clk_codec', '')],
   lib=['sync'],
   issues=['Multi-bit bus through per-bit 2FF (incoherent)'],
   doc='''
   ## Issue 1 - Bit-wise 2FF synchronization of a multi-bit encoded bus

   - **Where:** {{L:ex09_top.sv:cdc_sync_2ff #\(.WIDTH\(4\)}}. That is four independent
     2FF chains on a one-hot bus.
   - **Category:** Multi-bit CDC / bus incoherency (also called "skew" or "data
     coherency" violation).
   - **JG view:** An `ndff_bus` or `ndff` scheme is recognized, plus a
     **multi-bit / convergence** violation because the synchronized bits are
     combined at {{L:ex09_top.sv:illegal_mode <= !}}.
   - **Failure:** Going from RX (0010) to TX (0100) changes **two** bits. Each bit's
     synchronizer resolves on its own, so one can take 1 cycle longer than the other.
     The codec then sees 0000 or 0110 for one cycle. Both are illegal, so
     `illegal_mode` fires and a fatal error is raised during a perfectly legal mode
     change. Every per-bit synchronizer is individually "correct"; the bug is in
     using them on a **bus**.
   - **Fix (pick one):**
     - Hold the bus stable and send a qualifier through a single 2FF (MUX
       recirculation / enable-sync, see ex21).
     - Use a req/ack handshake (ex18).
     - If transitions are only between neighbours, Gray-encode the mode so only 1 bit
       changes per transition. That does not work for arbitrary one-hot jumps.
   ''')

# ---------------------------------------------------------------------------
ex(10, 'Event counter read by a performance monitor',
   files=[('ev_counter.sv', r'''
module ev_counter (
  input  logic       clk_ev,
  input  logic       rst_ev_n,
  input  logic       ev,
  output logic [7:0] count
);
  always_ff @(posedge clk_ev or negedge rst_ev_n) begin
    if (!rst_ev_n) count <= '0;
    else if (ev)   count <= count + 8'd1;
  end
endmodule
'''), ('ex10_top.sv', r'''
module ex10_top (
  input  logic       clk_ev,
  input  logic       rst_ev_n,
  input  logic       clk_mon,
  input  logic       rst_mon_n,
  input  logic       ev,
  output logic [7:0] delta,
  output logic [7:0] snapshot
);
  logic [7:0] count, count_mon, count_prev;

  ev_counter u_cnt (.clk_ev, .rst_ev_n, .ev, .count);

  cdc_sync_2ff #(.WIDTH(8)) u_sync_cnt (
    .clk_dst  (clk_mon),
    .rst_dst_n(rst_mon_n),
    .d_async  (count),
    .q_sync   (count_mon)
  );

  always_ff @(posedge clk_mon or negedge rst_mon_n) begin
    if (!rst_mon_n) begin
      count_prev <= '0;
      delta      <= '0;
      snapshot   <= '0;
    end else begin
      count_prev <= count_mon;
      delta      <= count_mon - count_prev;
      snapshot   <= count_mon;
    end
  end
endmodule
''')],
   spec='''
   A free-running event counter in `clk_ev` is sampled by a performance monitor.
   The monitor reports the count and the number of events since the last sample
   (`delta`). Software expects `delta` to be small and never to jump backwards.
   ''',
   clocks=[('clk_ev', '800 MHz', ''), ('clk_mon', '100 MHz', 'asynchronous')],
   resets=[('rst_ev_n', 'low', 'clk_ev', ''), ('rst_mon_n', 'low', 'clk_mon', '')],
   lib=['sync'],
   issues=['Binary counter crossing through per-bit sync (needs Gray)'],
   doc='''
   ## Issue 1 - Binary counter synchronized bit-by-bit

   - **Where:** {{L:ex10_top.sv:cdc_sync_2ff #\(.WIDTH\(8\)\) u_sync_cnt}} on a **binary**
     `count` from {{L:ev_counter.sv:count <= count \+ 8'd1}}.
   - **JG view:** `convergence_check` (CNV_ST_CONV) at `delta`: separately synchronized
     bits of one value are combined in the destination. With `PROTO=1` the generated
     Gray-code check fails as well.
   - **Failure:** 0x7F -> 0x80 flips all 8 bits. The monitor can capture any mix,
     e.g. 0xFF or 0x00. `snapshot` is wrong and `delta` jumps by up to +/-128.
     Software sees the counter go backwards.
   - **Fix:** Convert to Gray in the source domain, **register the Gray value**, then
     synchronize it and convert back:

   ```systemverilog
   // clk_ev
   always_ff @(posedge clk_ev) gray_q <= count_next ^ (count_next >> 1);
   // clk_mon
   cdc_sync_2ff #(.WIDTH(8)) u_sync (.d_async(gray_q), .q_sync(gray_mon), ...);
   for (int i=7;i>=0;i--) bin_mon[i] = ^gray_mon[7:i];
   ```
   This only works if the counter changes by **at most 1 per source clock**. Here
   it does.
   - **Follow-up:** Gray sync guarantees each sample is a *real* past value. It does
     **not** guarantee the monitor sees every value: clk_ev is 8x faster, so values
     are skipped. That is fine for `delta`.
   ''')

# ---------------------------------------------------------------------------
ex(11, 'Gray-coded write pointer for a rate monitor',
   files=[('ptr_gen.sv', r'''
module ptr_gen (
  input  logic       clk_w,
  input  logic       rst_w_n,
  input  logic       inc,
  output logic [4:0] ptr_bin,
  output logic [4:0] ptr_gray
);
  always_ff @(posedge clk_w or negedge rst_w_n) begin
    if (!rst_w_n)  ptr_bin <= '0;
    else if (inc)  ptr_bin <= ptr_bin + 5'd1;
  end

  assign ptr_gray = ptr_bin ^ (ptr_bin >> 1);
endmodule
'''), ('ex11_top.sv', r'''
module ex11_top (
  input  logic       clk_w,
  input  logic       rst_w_n,
  input  logic       clk_r,
  input  logic       rst_r_n,
  input  logic       inc,
  output logic [4:0] wptr_r_bin
);
  logic [4:0] ptr_bin, ptr_gray, gray_r;

  ptr_gen u_ptr (.clk_w, .rst_w_n, .inc, .ptr_bin, .ptr_gray);

  cdc_sync_2ff #(.WIDTH(5)) u_sync (
    .clk_dst  (clk_r),
    .rst_dst_n(rst_r_n),
    .d_async  (ptr_gray),
    .q_sync   (gray_r)
  );

  always_ff @(posedge clk_r or negedge rst_r_n) begin
    if (!rst_r_n) wptr_r_bin <= '0;
    else for (int i = 0; i < 5; i++) wptr_r_bin[i] <= ^(gray_r >> i);
  end
endmodule
''')],
   spec='''
   A write pointer is sent to the read domain as Gray code so that only one bit
   changes per increment. The read side converts it back to binary.
   ''',
   clocks=[('clk_w', '250 MHz', ''), ('clk_r', '200 MHz', 'asynchronous')],
   resets=[('rst_w_n', 'low', 'clk_w', ''), ('rst_r_n', 'low', 'clk_r', '')],
   lib=['sync'],
   issues=['Gray code generated combinationally (glitch) before sync'],
   doc='''
   ## Issue 1 - Gray code is computed combinationally, not registered, before the crossing

   - **Where:** {{L:ptr_gen.sv:assign ptr_gray = ptr_bin}}. The synchronizer samples the
     output of XOR gates, not a flop.
   - **JG view:** `cdc_pair_logic` (CDC_PR_LOGC) at `u_sync.sync_q[0]`: there is logic
     (the XORs) between the source flops and the synchronizer. There is also
     `convergence_check` on `wptr_r_bin`.
   - **Failure:** "Only one bit changes" is true for the **settled** value. While the
     binary flops are switching, the XOR outputs can glitch. Take 0111 -> 1000: all
     binary bits change, so several Gray bits can pulse briefly even though only one
     should change. An asynchronous sampler can catch a glitch, so the read side sees a
     pointer value that never existed, for example one that is ahead of the real
     pointer. In a FIFO that means reading data that hasn't been written yet.
   - **Fix:** Keep the pointer **as a Gray register** (or register the Gray value) so
     the crossing starts at a flop:

   ```systemverilog
   logic [4:0] bin_next = ptr_bin + inc;
   always_ff @(posedge clk_w) ptr_gray <= bin_next ^ (bin_next >> 1);
   ```
   ''')

# ---------------------------------------------------------------------------
ex(12, 'Two-flag start condition for a crypto core',
   files=[('ex12_top.sv', r'''
module ex12_top (
  input  logic clk_host,
  input  logic rst_host_n,
  input  logic clk_crypto,
  input  logic rst_crypto_n,
  input  logic key_load,
  input  logic msg_load,
  input  logic job_done,
  output logic start,
  output logic busy
);
  // ---------------- host domain ----------------
  logic key_valid, msg_valid;
  always_ff @(posedge clk_host or negedge rst_host_n) begin
    if (!rst_host_n) begin
      key_valid <= 1'b0;
      msg_valid <= 1'b0;
    end else begin
      if (key_load) key_valid <= 1'b1;
      if (msg_load) msg_valid <= 1'b1;
      if (job_done) begin
        key_valid <= 1'b0;
        msg_valid <= 1'b0;
      end
    end
  end

  // ---------------- crypto domain ----------------
  logic key_valid_c, msg_valid_c;

  cdc_sync_2ff u_sync_key (
    .clk_dst(clk_crypto), .rst_dst_n(rst_crypto_n),
    .d_async(key_valid),  .q_sync(key_valid_c)
  );
  cdc_sync_2ff u_sync_msg (
    .clk_dst(clk_crypto), .rst_dst_n(rst_crypto_n),
    .d_async(msg_valid),  .q_sync(msg_valid_c)
  );

  logic both_q;
  always_ff @(posedge clk_crypto or negedge rst_crypto_n) begin
    if (!rst_crypto_n) begin
      both_q <= 1'b0;
      start  <= 1'b0;
      busy   <= 1'b0;
    end else begin
      both_q <= key_valid_c & msg_valid_c;
      start  <= key_valid_c & msg_valid_c & ~both_q;
      if (key_valid_c & msg_valid_c & ~both_q) busy <= 1'b1;
      else if (!key_valid_c && !msg_valid_c)   busy <= 1'b0;
    end
  end
endmodule
''')],
   spec='''
   The host loads a key and a message (in either order, possibly in the **same
   cycle**) and clears both flags together when the job completes. The crypto core
   starts exactly **once** when it sees both flags set. While a job is running it must
   never see "key present, message absent".
   ''',
   clocks=[('clk_host', '200 MHz', ''), ('clk_crypto', '350 MHz', 'asynchronous')],
   resets=[('rst_host_n', 'low', 'clk_host', ''), ('rst_crypto_n', 'low', 'clk_crypto', '')],
   lib=['sync'],
   issues=['Reconvergence of separately synchronized signals'],
   doc='''
   ## Issue 1 - Reconvergence of two independently synchronized, related signals

   - **Where:** `key_valid` and `msg_valid` each go through their own 2FF
     ({{L:ex12_top.sv:u_sync_key}}, {{L:ex12_top.sv:u_sync_msg}}) and are combined at
     {{L:ex12_top.sv:start  <= key_valid_c & msg_valid_c}}.
   - **JG view:** **Convergence** violation (e.g. `cdc_convergence` / CNV_*)
     at `both_q`, `start` and `busy`. Each NDFF scheme by itself is fine.
   - **Failure:** On `job_done` both flags fall together in clk_host. Their
     synchronizers can resolve one cycle apart. For one clk_crypto cycle the core sees
     `key_valid_c=1, msg_valid_c=0`, the state the spec forbids. The reverse case is
     worse. If a new job loads both flags in the same cycle, one flag can arrive
     before the other: `start` fires correctly, but with less data-setup margin than
     intended. If the falling edges are skewed and then both re-rise, `start` can
     fire twice for the same job.
   - **Fix:** Combine in the **source** domain and send **one** signal:

   ```systemverilog
   always_ff @(posedge clk_host) job_ready <= key_valid & msg_valid; // single source flop
   cdc_sync_2ff u_sync (.d_async(job_ready), ...);
   ```
   Or send a 2-bit Gray-coded state, or use a handshake.
   ''')

# ---------------------------------------------------------------------------
ex(13, 'Shared enable for two consumer blocks',
   files=[('consumer.sv', r'''
module consumer (
  input  logic clk,
  input  logic rst_n,
  input  logic en_async,
  output logic en_sync,
  output logic [3:0] beat
);
  cdc_sync_2ff u_sync (
    .clk_dst(clk), .rst_dst_n(rst_n), .d_async(en_async), .q_sync(en_sync)
  );

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n)       beat <= '0;
    else if (en_sync) beat <= beat + 4'd1;
    else              beat <= '0;
  end
endmodule
'''), ('ex13_top.sv', r'''
module ex13_top (
  input  logic       clk_a,
  input  logic       rst_a_n,
  input  logic       clk_b,
  input  logic       rst_b_n,
  input  logic       set_en,
  input  logic       clr_en,
  output logic [3:0] beat_left,
  output logic [3:0] beat_right,
  output logic       lockstep_err
);
  logic run_en;
  always_ff @(posedge clk_a or negedge rst_a_n) begin
    if (!rst_a_n)    run_en <= 1'b0;
    else if (set_en) run_en <= 1'b1;
    else if (clr_en) run_en <= 1'b0;
  end

  logic en_left, en_right;

  consumer u_left  (.clk(clk_b), .rst_n(rst_b_n), .en_async(run_en),
                    .en_sync(en_left),  .beat(beat_left));
  consumer u_right (.clk(clk_b), .rst_n(rst_b_n), .en_async(run_en),
                    .en_sync(en_right), .beat(beat_right));

  // Left and right lanes must always run in lockstep.
  always_ff @(posedge clk_b or negedge rst_b_n) begin
    if (!rst_b_n) lockstep_err <= 1'b0;
    else          lockstep_err <= lockstep_err | (beat_left != beat_right);
  end
endmodule
''')],
   spec='''
   One run-enable in domain A starts two identical lanes in domain B. The lanes
   must stay in exact lockstep. `lockstep_err` is a sticky safety alarm.
   ''',
   clocks=[('clk_a', '100 MHz', ''), ('clk_b', '300 MHz', 'asynchronous')],
   resets=[('rst_a_n', 'low', 'clk_a', ''), ('rst_b_n', 'low', 'clk_b', '')],
   lib=['sync'],
   issues=['Divergence: one source synchronized twice in the same domain'],
   doc='''
   ## Issue 1 - Divergence: one source -> two synchronizers -> same destination domain

   - **Where:** `run_en` goes into **two** synchronizers in clk_b, one inside each
     `consumer` ({{L:consumer.sv:cdc_sync_2ff u_sync}}), instantiated at
     {{L:ex13_top.sv:consumer u_left}} and {{L:ex13_top.sv:consumer u_right}}. The
     results reconverge at {{L:ex13_top.sv:beat_left != beat_right}}.
   - **JG view:** Only a **Warning**: `cdc_pair_fanout` (CDC_PR_FOUT) on `run_en`.
     The divergence reconverges after sequential logic (the beat counters), so JG's
     convergence check doesn't reach it. **Lesson: never dismiss CDC warnings unread.**
   - **Failure:** The two synchronizers can resolve the same edge one cycle apart.
     One lane starts a cycle earlier, the beats differ, and `lockstep_err` latches
     with no hardware fault present. This is a false safety alarm that a
     simulation without metastability modelling will **never** show.
   - **Why it's hidden:** Each `consumer` is correct when reviewed alone. The bug
     only appears at integration. This is a good argument for running CDC at the
     top level, not just per block.
   - **Fix:** Synchronize **once** at the top and give both lanes the same
     synchronized enable. Remove the synchronizer from `consumer` and add a port
     comment saying the input must be synchronous.
   ''')

# ---------------------------------------------------------------------------
ex(14, 'Timestamp transfer using a Gray-coded counter',
   files=[('gray_counter.sv', r'''
module gray_counter #(parameter int W = 6) (
  input  logic         clk,
  input  logic         rst_n,
  input  logic         inc,
  output logic [W-1:0] gray_q
);
  logic [W-1:0] bin_q, bin_nxt;

  assign bin_nxt = bin_q + {{(W-1){1'b0}}, inc};

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      bin_q  <= '0;
      gray_q <= '0;
    end else begin
      bin_q  <= bin_nxt;
      gray_q <= bin_nxt ^ (bin_nxt >> 1);
    end
  end
endmodule
'''), ('ex14_top.sv', r'''
module ex14_top (
  input  logic       clk_ts,
  input  logic       rst_ts_n,
  input  logic       clk_log,
  input  logic       rst_log_n,
  input  logic       tick,
  output logic [5:0] ts_log
);
  logic [5:0] gray_ts, gray_log;

  gray_counter #(.W(6)) u_cnt (
    .clk(clk_ts), .rst_n(rst_ts_n), .inc(tick), .gray_q(gray_ts)
  );

  cdc_sync_2ff #(.WIDTH(6)) u_sync (
    .clk_dst  (clk_log),
    .rst_dst_n(rst_log_n),
    .d_async  (gray_ts),
    .q_sync   (gray_log)
  );

  always_ff @(posedge clk_log or negedge rst_log_n) begin
    if (!rst_log_n) ts_log <= '0;
    else for (int i = 0; i < 6; i++) ts_log[i] <= ^(gray_log >> i);
  end
endmodule
''')],
   spec='''
   A timestamp counter in `clk_ts` (increments by at most 1 per clock) is passed to
   a logger. Each value the logger sees must be a timestamp that really existed
   (values may be skipped).
   ''',
   clocks=[('clk_ts', '125 MHz', ''), ('clk_log', '100 MHz', 'asynchronous')],
   resets=[('rst_ts_n', 'low', 'clk_ts', ''), ('rst_log_n', 'low', 'clk_log', '')],
   lib=['sync'],
   clean=True,
   issues=['CLEAN: registered Gray counter + bus sync'],
   constraints_extra='''
   # The crossing bus is Gray-coded at the source (tool proves it with -signal_config -prove)
   check_cdc -signal_config -add_gray_code {u_cnt.gray_q}
   ''',
   doc='''
   ## Why this is clean

   - The Gray value is **computed from the next binary value and registered**
     ({{L:gray_counter.sv:gray_q <= bin_nxt}}), so the crossing starts at a flop and
     cannot glitch. Compare with ex11.
   - The counter moves by at most 1 per `clk_ts`, so exactly **one** Gray bit changes per
     source cycle. If the 1-bit change is caught late, the logger simply sees the
     previous value. Any sample is a value that really existed.
   - Binary is restored **after** synchronization, in the destination domain.

   ## Expected tool behaviour / discussion

   - JG reports `convergence_check` (CNV_ST_CONV) at `ts_log`: the Gray->binary XOR
     chain combines separately synchronized bits. The reference constraints declare the
     source with `check_cdc -signal_config -add_gray_code {u_cnt.gray_q}`
     (prove it with `check_cdc -signal_config -prove`). JG 2019.12 still reports the
     convergence, so the correct response is a **justified waiver**: "Gray-coded,
     single-step increment, registered at source, decoded only after synchronization".
     Compare ex10, where the same JG message points to a real bug.
   - Trap for reviewers: Gray code is only safe if the pointer cannot jump by more than 1.
     If someone later adds `load` or `clear` logic that jumps the counter, this
     becomes a bug.
   ''')
