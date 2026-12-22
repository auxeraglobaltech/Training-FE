# ex21 - Threshold register using MUX-recirculation sync

Software writes a 12-bit threshold. The comparator in `clk_b` must always use a
threshold that software really wrote. `busy_a` tells software when the previous
update is still in flight; writes while busy are ignored. `level_b` is a primary
input in the `clk_b` domain.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_a` | 50 MHz |  |
| `clk_b` | 250 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_a_n` | low | clk_a |  |
| `rst_b_n` | low | clk_b |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_21.f`
- Top: `ex21_top`
- Run: `make -C jg EX=21` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
