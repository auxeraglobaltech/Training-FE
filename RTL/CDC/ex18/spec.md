# ex18 - Configuration word transfer with 4-phase handshake

A 32-bit configuration word is moved from `clk_s` to `clk_d` with a full
4-phase req/ack handshake. The sender may only issue `send` when `ready` is high.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_s` | 100 MHz |  |
| `clk_d` | 133 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_s_n` | low | clk_s |  |
| `rst_d_n` | low | clk_d |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_18.f`
- Top: `ex18_top`
- Run: `make -C jg EX=18` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
