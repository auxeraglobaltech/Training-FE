# ex13 - Shared enable for two consumer blocks

One run-enable in domain A starts two identical lanes in domain B. The lanes
must stay in exact lockstep. `lockstep_err` is a sticky safety alarm.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_a` | 100 MHz |  |
| `clk_b` | 300 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_a_n` | low | clk_a |  |
| `rst_b_n` | low | clk_b |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_13.f`
- Top: `ex13_top`
- Run: `make -C jg EX=13` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
