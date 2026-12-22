// Day 2 lab - move frames over a 64-bit AXI-Stream with random stalls
// xrun -sv macsec_pkg.sv lab2_axis.sv
//
// Why it is written this way: the first version had the driver, the ready
// generator and the monitor all on plain @(posedge clk). The driver resumes
// after the edge and schedules the NEXT beat with <=; whether the monitor then
// sees the old or the new beat depends on which process the simulator runs
// first. Xcelium ran the monitor first and passed. Verilator committed the
// driver's update first, so the monitor saw beat N+1 on the edge that accepted
// beat N, lost a beat and reported "frame N mismatch".
// Fix: every reader samples through a clocking block (#1step, the value just
// before the edge) and every writer changes its signals #1 after the edge.
// Nothing changes AT the edge, so process order no longer matters.
// The outputs are driven with an explicit #1 rather than clocking-block
// outputs because Verilator 5.38 applies a clocking drive issued in the same
// time step as the clocking event one cycle late; Xcelium does not.
interface axis_if (input logic clk, input logic rst_n);
  logic        tvalid = 0, tready = 0, tlast = 0, tuser = 0;
  logic [63:0] tdata  = 0;
  logic [7:0]  tkeep  = 0;

  // Source side: reads the ready it was offered at this edge
  clocking drv_cb @(posedge clk);
    default input #1step;
    input tready;
  endclocking

  // Passive: sees exactly what the flops at this edge see
  clocking mon_cb @(posedge clk);
    default input #1step;
    input tvalid, tready, tdata, tkeep, tlast, rst_n;
  endclocking

  // The four rules every packet stream must obey
  a_hold_valid: assert property (@(posedge clk) disable iff (!rst_n)
    tvalid && !tready |=> tvalid);
  a_hold_data:  assert property (@(posedge clk) disable iff (!rst_n)
    tvalid && !tready |=> $stable(tdata) && $stable(tkeep) && $stable(tlast));
  a_keep_full:  assert property (@(posedge clk) disable iff (!rst_n)
    tvalid && !tlast |-> tkeep == 8'hFF);
  // On the last beat tkeep has no holes: 01,03,07,0F,1F,3F,7F,FF
  a_keep_last:  assert property (@(posedge clk) disable iff (!rst_n)
    tvalid && tlast |-> tkeep != 0 && ((tkeep & (tkeep + 8'h1)) == 0));
endinterface

module lab2_axis;
  import macsec_pkg::*;
  logic clk = 0, rst_n = 0;
  always #5 clk = ~clk;
  axis_if s (clk, rst_n);

  bytes_t sent [$];
  int     got, stalls;

  // Byte 0 of the frame goes to tdata[7:0]. Always called right after an
  // edge; each beat changes the bus #1 later (output skew).
  task automatic drive(bytes_t f);
    for (int i = 0; i < f.size(); i += 8) begin
      logic [63:0] d = 0;
      logic [7:0]  k = 0;
      for (int b = 0; b < 8; b++)
        if (i+b < f.size()) begin d[8*b +: 8] = f[i+b]; k[b] = 1; end
      #1 s.tvalid = 1; s.tdata = d; s.tkeep = k; s.tlast = (i+8 >= f.size());
      // The beat is taken on the first edge where the sampled tready is 1
      do @(s.drv_cb); while (!s.drv_cb.tready);
    end
    #1 s.tvalid = 0; s.tlast = 0;
  endtask

  // Receiver back-pressure, ready about 70% of the time, also #1 after the edge
  always @(posedge clk) begin #1 s.tready = ($urandom_range(9) < 7); end

  // Monitor: samples only accepted beats, using pre-edge values
  bytes_t cur;
  always @(s.mon_cb) if (s.mon_cb.rst_n) begin
    if (s.mon_cb.tvalid && !s.mon_cb.tready) stalls++;
    if (s.mon_cb.tvalid && s.mon_cb.tready) begin
      automatic bytes_t beat;
      for (int b = 0; b < 8; b++)
        if (s.mon_cb.tkeep[b]) begin
          beat = new[1]; beat[0] = s.mon_cb.tdata[8*b +: 8];
          cur = cat(cur, beat);
        end
      if (s.mon_cb.tlast) begin
        automatic bytes_t e = sent.pop_front();
        if (!same(cur, e)) $error("frame %0d mismatch", got);
        got++;
        cur = new[0];
      end
    end
  end

  // Line-rate arithmetic: frames per second at a given speed
  function automatic real mfps(real gbps, int frame, int extra);
    return gbps * 1000.0 / (8.0 * (frame + extra + 20));  // 8 preamble + 12 IPG
  endfunction

  initial begin
    static eth_frame f = new();
    bytes_t w;
    repeat (4) @(s.drv_cb); #1 rst_n = 1;
    for (int i = 0; i < 200; i++) begin
      if (!f.randomize() with { err == ETH_OK; plen inside {[46:200]}; }) $fatal(1, "rand");
      w = f.pack();
      sent.push_back(w);
      drive(w);
      if ($urandom_range(1)) repeat ($urandom_range(3)) @(s.drv_cb);
    end
    repeat (20) @(s.drv_cb);
    if (got != 200) $fatal(1, "lost frames: got %0d", got);
    $display("%0d frames matched, %0d stalled cycles", got, stalls);
    $display("100G line rate, 64B frames : %0.1f Mfps plain, %0.1f Mfps with 32B MACsec overhead",
             mfps(100, 64, 0), mfps(100, 64, 32));
    $display("100G line rate, 1518B      : %0.2f Mfps plain, %0.2f Mfps with MACsec",
             mfps(100, 1518, 0), mfps(100, 1518, 32));
    $finish;
  end
endmodule
