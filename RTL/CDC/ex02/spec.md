# ex02 - Runtime gain register for a DSP datapath

Software writes `gain` and `offset` through a simple config port at any time,
**including while samples are streaming**. The DSP block computes
`out = in * gain + offset` on every valid sample.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_cfg` | 50 MHz | register/config clock |
| `clk_dsp` | 491.52 MHz | sample clock, asynchronous to clk_cfg |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_cfg_n` | low | clk_cfg |  |
| `rst_dsp_n` | low | clk_dsp |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_02.f`
- Top: `ex02_top`
- Run: `make -C jg EX=02` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
