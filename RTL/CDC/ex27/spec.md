# ex27 - Power-on reset distribution for two domains

A single asynchronous power-on reset `por_n` (from a pad / POR cell) must
reset two clock domains. All flops must leave reset **in the same clock cycle of
their own domain**. A one-hot FSM must never be seen with 0 or 2 bits set.
`go` is a primary input in the `clk_a` domain.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_a` | 200 MHz |  |
| `clk_b` | 75 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `por_n` | low | async | raw pad reset, asserts/deasserts at any time |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_27.f`
- Top: `ex27_top`
- Run: `make -C jg EX=27` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
