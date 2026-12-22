# ex14 - Timestamp transfer using a Gray-coded counter

A timestamp counter in `clk_ts` (increments by at most 1 per clock) is passed to
a logger. Each value the logger sees must be a timestamp that really existed
(values may be skipped).

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_ts` | 125 MHz |  |
| `clk_log` | 100 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_ts_n` | low | clk_ts |  |
| `rst_log_n` | low | clk_log |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_14.f`
- Top: `ex14_top`
- Run: `make -C jg EX=14` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
