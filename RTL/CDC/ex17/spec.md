# ex17 - Credit return from a fast egress port

The core issues flits and spends a credit for each one. The egress port returns
one credit per flit it sends. The port can send a flit **every** `clk_eg` cycle
during a burst. Lost credits eventually deadlock the link.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_eg` | 400 MHz |  |
| `clk_core` | 100 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_eg_n` | low | clk_eg |  |
| `rst_core_n` | low | clk_core |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_17.f`
- Top: `ex17_top`
- Run: `make -C jg EX=17` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
