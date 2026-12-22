# ex10 - Event counter read by a performance monitor

A free-running event counter in `clk_ev` is sampled by a performance monitor.
The monitor reports the count and the number of events since the last sample
(`delta`). Software expects `delta` to be small and never to jump backwards.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_ev` | 800 MHz |  |
| `clk_mon` | 100 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_ev_n` | low | clk_ev |  |
| `rst_mon_n` | low | clk_mon |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_10.f`
- Top: `ex10_top`
- Run: `make -C jg EX=10` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
