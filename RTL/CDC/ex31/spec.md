# ex31 - Status synchronizer inside a retention domain

Domain A drives a status flag that domain B observes. Domain A can be reset
independently (`rst_a_n`, already synchronized to `clk_a`). Domain B is reset from a
raw pad reset `por_b_n` through a local reset synchronizer.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_a` | 150 MHz |  |
| `clk_b` | 400 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_a_n` | low | clk_a | independent domain-A reset |
| `por_b_n` | low | async | raw pad reset for domain B |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_31.f`
- Top: `ex31_top`
- Run: `make -C jg EX=31` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
