# ex05 - Idle indication for a power controller

The power management unit may gate the engine when it reports quiet
(FIFO empty **and** no job active). Gating while the engine is busy corrupts data.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_eng` | 600 MHz | engine clock |
| `clk_pmu` | 32 MHz | always-on PMU clock, asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_eng_n` | low | clk_eng |  |
| `rst_pmu_n` | low | clk_pmu |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_05.f`
- Top: `ex05_top`
- Run: `make -C jg EX=05` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
