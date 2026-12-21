# ex16 - Doorbell from a mailbox to a fast core

A mailbox register write rings a doorbell. The core must see exactly one
pulse per ring. Software rings at most once every 10 `clk_mb` cycles (enforced
by the bus protocol).

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_mb` | 100 MHz |  |
| `clk_core` | 600 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_mb_n` | low | clk_mb |  |
| `rst_core_n` | low | clk_core |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_16.f`
- Top: `ex16_top`
- Run: `make -C jg EX=16` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
