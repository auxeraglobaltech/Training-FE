# ex15 - Packet-drop event counter

The network pipeline emits a single-cycle `pkt_drop` strobe for each dropped
packet. A statistics block on a slower clock must count **every** drop.
Drops are separated by at least 4 `clk_net` cycles.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_net` | 500 MHz | fast |
| `clk_stat` | 50 MHz | slow, asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_net_n` | low | clk_net |  |
| `rst_stat_n` | low | clk_stat |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_15.f`
- Top: `ex15_top`
- Run: `make -C jg EX=15` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
