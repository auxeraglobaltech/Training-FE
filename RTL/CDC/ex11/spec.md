# ex11 - Gray-coded write pointer for a rate monitor

A write pointer is sent to the read domain as Gray code so that only one bit
changes per increment. The read side converts it back to binary.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_w` | 250 MHz |  |
| `clk_r` | 200 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_w_n` | low | clk_w |  |
| `rst_r_n` | low | clk_r |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_11.f`
- Top: `ex11_top`
- Run: `make -C jg EX=11` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
