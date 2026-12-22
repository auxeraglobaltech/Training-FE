# ex32 - Run-time clock source selection

Software selects the core clock source (`clk_a` = PLL, `clk_b` = crystal) at run
time, for example to drop to the crystal before reprogramming the PLL. The core must
keep running correctly across the switch-over.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_cfg` | 50 MHz | config clock |
| `clk_a` | 800 MHz | PLL output |
| `clk_b` | 24 MHz | crystal, asynchronous to everything |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_cfg_n` | low | clk_cfg |  |
| `rst_core_n` | low | async | core reset, released only when clocks are stable |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_32.f`
- Top: `ex32_top`
- Run: `make -C jg EX=32` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
