# ex20 - Coefficient update using a synchronized load strobe

A filter coefficient is written in `clk_a` and must reach `clk_b`. A coefficient
DMA engine can write a new coefficient on **every** `clk_a` cycle for a block of 64
coefficients (only the last one matters, but the intermediate values must never
be corrupted).

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_a` | 400 MHz | DMA/bus clock |
| `clk_b` | 100 MHz | filter clock, asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_a_n` | low | clk_a |  |
| `rst_b_n` | low | clk_b |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_20.f`
- Top: `ex20_top`
- Run: `make -C jg EX=20` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
