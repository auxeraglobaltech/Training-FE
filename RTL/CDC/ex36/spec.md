# ex36 - Three-domain job pipeline

A job request flows A -> B -> C. Block B forwards the request when it is ready.
Block C counts cycles while a job is running, and stops if B reports a fault.
Each block was written by a different engineer and "passed CDC" on its own.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_a` | 100 MHz |  |
| `clk_b` | 233 MHz | asynchronous |
| `clk_c` | 411 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_a_n` | low | clk_a |  |
| `rst_b_n` | low | clk_b |  |
| `rst_c_n` | low | clk_c |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_36.f`
- Top: `ex36_top`
- Run: `make -C jg EX=36` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
