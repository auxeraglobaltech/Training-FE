# ex22 - Timer reload value with a load-enable mux

Software writes a 16-bit reload value. The timer uses it from the next reload.
Writes are rare (at most one per millisecond).

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_bus` | 200 MHz |  |
| `clk_tmr` | 32 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_bus_n` | low | clk_bus |  |
| `rst_tmr_n` | low | clk_tmr |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_22.f`
- Top: `ex22_top`
- Run: `make -C jg EX=22` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
