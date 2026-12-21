# ex34 - Clock gating for an idle-able engine

Two blocks on `clk` are clock-gated to save power:
- the engine, gated off whenever it is not busy (`eng_busy`, a `clk`-domain input)
- the DSP, gated by an enable from the power manager on `clk_pmu`.

`test_en` is a static DFT control (0 in mission mode).

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk` | 1 GHz | functional clock |
| `clk_pmu` | 32 MHz | PMU clock, asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_n` | low | clk |  |
| `rst_pmu_n` | low | clk_pmu |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_34.f`
- Top: `ex34_top`
- Run: `make -C jg EX=34` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
