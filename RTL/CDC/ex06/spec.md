# ex06 - Hand-written request synchronizer

Domain A drives two level signals, `req_a` and `hold_a`. Domain B needs a
synchronized `req_b`, an active-low `hold_b_n` that is also forced low-active
(asserted) when `en_b` is low, and an "early" indication for performance counters.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_a` | 250 MHz |  |
| `clk_b` | 400 MHz | asynchronous to clk_a |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_a_n` | low | clk_a |  |
| `rst_b_n` | low | clk_b |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_06.f`
- Top: `ex06_top`
- Run: `make -C jg EX=06` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
