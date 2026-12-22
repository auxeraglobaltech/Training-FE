# ex29 - Watchdog and software reset for an accelerator

The accelerator is reset by its functional reset `rst_acc_n`, by a software
reset bit, or by a watchdog bite. The software reset bit and watchdog live in the
config domain. `acc_go` is a primary input in `clk_acc`.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_cfg` | 50 MHz |  |
| `clk_acc` | 700 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_cfg_n` | low | clk_cfg |  |
| `rst_acc_n` | low | clk_acc |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_29.f`
- Top: `ex29_top`
- Run: `make -C jg EX=29` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
