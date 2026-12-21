# CDC bug-hunt - JasperGold CDC training examples

37 small, synthesizable SystemVerilog designs with clock-domain and reset-domain crossings. **Some are correct and some contain one or more CDC/RDC bugs.** Your job is to find every bug with JasperGold CDC plus your own review, explain how it fails in silicon, and fix it.

## Layout

```
RTL/CDC/
├── README.md                 this file
├── lib/                      shared synchronizer cells (cdc_sync_2ff, cdc_pulse_sync, cdc_reset_sync)
├── exNN/
│   ├── spec.md               what the block must do, its clocks and resets
│   ├── rtl/*.sv              the design (top module = exNN_top)
│   └── constraints.tcl       YOU write this (start from jg/constraints_template.tcl)
├── flists/flist_NN.f         filelist for exNN (paths relative to RTL/CDC)
└── jg/                       run_cdc.tcl, Makefile, constraints_template.tcl
```

## Running

```bash
cd RTL/CDC
cp jg/constraints_template.tcl ex05/constraints.tcl   # then edit it from ex05/spec.md
make -C jg EX=05             # batch: report in jg/out/ex05/violations.csv
make -C jg EX=05 GUI=1       # same, then stay in the JasperGold GUI for debug
make -C jg EX=05 PROTO=1     # also formally prove the CDC protocol checks
```

JasperGold must be on your `PATH` (`jg`). On this server it is `/man-vol1/tools/install/jasper_2019.12/bin`.

Simulation compile check (Xcelium): `xrun -sv -elaborate -top ex05_top -f flists/flist_05.f`.

## Rules of the game

1. Read `spec.md` first. The spec defines what counts as "correct". Frequencies and traffic patterns matter.
2. Write `constraints.tcl`: every clock and every reset. Assign primary inputs to their domains where the spec says so.
3. Run JG CDC and classify **every** violation:
   - **Bug**: give the failure scenario (what goes wrong in silicon, cycle by cycle) and a fix.
   - **Constraint/waiver**: give the written justification. A waiver without evidence is a bug in review.
4. A clean tool report does not mean a clean design. Some bugs are only visible to protocol checks (`PROTO=1`) or to a human who checks pulse widths, frequency ratios and data stability.
5. Some designs are correct. Saying "no bugs" is a valid answer if you can defend it.
6. Hand in a findings table per example:

   | # | Signal / location | Category | Real bug? | Failure scenario | Fix |
   |---|---|---|---|---|---|

## Review checklist

- Does every signal that crosses a domain go through an appropriate synchronizer?
- Is the crossing launched from a **flop**, with no combinational logic in front?
- Synchronizer: enough stages, same clock and same edge, no logic between stages, no fanout from stage 1?
- Multi-bit: Gray code (and one step at a time), handshake, MUX-recirculation, or FIFO?
- Signals synchronized separately and then combined (reconvergence)? One source synchronized twice?
- Pulses: is the pulse wide enough for the destination? Are pulses spaced far enough apart?
- Handshakes: is the data held stable until it has been captured? Is the handshake fully closed?
- Resets: asserted asynchronously, released synchronously, **by the right clock**? Any combinational resets?
- Reset-domain crossings: can a reset assertion in one block corrupt a block that keeps running?
- Clocks: glitch-free muxing? Latch-based clock gating? Enables synchronized to the clock they gate?

## Examples

### Group A - Basic crossings

| Example | Title | Filelist |
|---|---|---|
| [ex01](ex01/spec.md) | Link-up status into the system domain | `flists/flist_01.f` |
| [ex02](ex02/spec.md) | Runtime gain register for a DSP datapath | `flists/flist_02.f` |
| [ex03](ex03/spec.md) | Peripheral interrupt status/clear registers | `flists/flist_03.f` |

### Group B - Synchronizer structure

| Example | Title | Filelist |
|---|---|---|
| [ex04](ex04/spec.md) | DMA busy flag polled by the CPU | `flists/flist_04.f` |
| [ex05](ex05/spec.md) | Idle indication for a power controller | `flists/flist_05.f` |
| [ex06](ex06/spec.md) | Hand-written request synchronizer | `flists/flist_06.f` |
| [ex07](ex07/spec.md) | Error flag sent to a safety monitor | `flists/flist_07.f` |
| [ex08](ex08/spec.md) | Mode enable for a high-speed serializer | `flists/flist_08.f` |

### Group C - Multi-bit data

| Example | Title | Filelist |
|---|---|---|
| [ex09](ex09/spec.md) | Operating-mode bus for a codec | `flists/flist_09.f` |
| [ex10](ex10/spec.md) | Event counter read by a performance monitor | `flists/flist_10.f` |
| [ex11](ex11/spec.md) | Gray-coded write pointer for a rate monitor | `flists/flist_11.f` |
| [ex12](ex12/spec.md) | Two-flag start condition for a crypto core | `flists/flist_12.f` |
| [ex13](ex13/spec.md) | Shared enable for two consumer blocks | `flists/flist_13.f` |
| [ex14](ex14/spec.md) | Timestamp transfer using a Gray-coded counter | `flists/flist_14.f` |

### Group D - Pulses, handshakes and qualified data

| Example | Title | Filelist |
|---|---|---|
| [ex15](ex15/spec.md) | Packet-drop event counter | `flists/flist_15.f` |
| [ex16](ex16/spec.md) | Doorbell from a mailbox to a fast core | `flists/flist_16.f` |
| [ex17](ex17/spec.md) | Credit return from a fast egress port | `flists/flist_17.f` |
| [ex18](ex18/spec.md) | Configuration word transfer with 4-phase handshake | `flists/flist_18.f` |
| [ex19](ex19/spec.md) | Sample-rate update handshake | `flists/flist_19.f` |
| [ex20](ex20/spec.md) | Coefficient update using a synchronized load strobe | `flists/flist_20.f` |
| [ex21](ex21/spec.md) | Threshold register using MUX-recirculation sync | `flists/flist_21.f` |
| [ex22](ex22/spec.md) | Timer reload value with a load-enable mux | `flists/flist_22.f` |

### Group E - Asynchronous FIFOs

| Example | Title | Filelist |
|---|---|---|
| [ex23](ex23/spec.md) | Asynchronous FIFO (variant A) | `flists/flist_23.f` |
| [ex24](ex24/spec.md) | Asynchronous FIFO (variant B) | `flists/flist_24.f` |
| [ex25](ex25/spec.md) | Asynchronous FIFO (variant C) | `flists/flist_25.f` |
| [ex26](ex26/spec.md) | Asynchronous FIFO (variant D) | `flists/flist_26.f` |

### Group F - Resets and reset-domain crossings

| Example | Title | Filelist |
|---|---|---|
| [ex27](ex27/spec.md) | Power-on reset distribution for two domains | `flists/flist_27.f` |
| [ex28](ex28/spec.md) | Reset for a protocol engine | `flists/flist_28.f` |
| [ex29](ex29/spec.md) | Watchdog and software reset for an accelerator | `flists/flist_29.f` |
| [ex30](ex30/spec.md) | Subsystem soft reset with a shared clock | `flists/flist_30.f` |
| [ex31](ex31/spec.md) | Status synchronizer inside a retention domain | `flists/flist_31.f` |

### Group G - Clock muxing and gating

| Example | Title | Filelist |
|---|---|---|
| [ex32](ex32/spec.md) | Run-time clock source selection | `flists/flist_32.f` |
| [ex33](ex33/spec.md) | Glitch-free clock switch | `flists/flist_33.f` |
| [ex34](ex34/spec.md) | Clock gating for an idle-able engine | `flists/flist_34.f` |

### Group H - Constraints, integration and capstone

| Example | Title | Filelist |
|---|---|---|
| [ex35](ex35/spec.md) | Boot-time configuration of a filter datapath | `flists/flist_35.f` |
| [ex36](ex36/spec.md) | Three-domain job pipeline | `flists/flist_36.f` |
| [ex37](ex37/spec.md) | Mini-SoC UART subsystem (capstone) | `flists/flist_37.f` |

Groups go roughly from easy to hard. ex37 is the capstone: it has several issues **and** several correct crossings.
