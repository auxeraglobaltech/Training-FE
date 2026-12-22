# ex33 - Glitch-free clock switch

The same requirement as ex32 (run-time switch between PLL and crystal), implemented
with a dedicated clock-switch block. Both source clocks are running whenever
a switch is requested.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_cfg` | 50 MHz |  |
| `clk_a` | 800 MHz | PLL |
| `clk_b` | 24 MHz | crystal, asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_cfg_n` | low | clk_cfg |  |
| `rst_sw_n` | low | async | clock-switch reset |
| `rst_core_n` | low | async | core reset |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_33.f`
- Top: `ex33_top`
- Run: `make -C jg EX=33` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
