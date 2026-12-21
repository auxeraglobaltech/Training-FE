# ex19 - Sample-rate update handshake

Software writes a new sample rate (in Hz). The audio domain must always run at
**exactly** the last value software wrote. Software may write again at any time,
including immediately after a previous write.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_s` | 200 MHz | bus clock |
| `clk_d` | 24.576 MHz | audio clock, asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_s_n` | low | clk_s |  |
| `rst_d_n` | low | clk_d |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_19.f`
- Top: `ex19_top`
- Run: `make -C jg EX=19` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
