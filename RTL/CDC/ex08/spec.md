# ex08 - Mode enable for a high-speed serializer

A config register bit `ser_en` enables a serializer and also wakes a low-power
domain. The serializer and low-power logic only need the enable "eventually";
a few cycles of latency are fine. `par_data` is a primary input already in
the `clk_ser` domain.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_cfg` | 100 MHz |  |
| `clk_ser` | 1.25 GHz | asynchronous |
| `clk_lp` | 32.768 kHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_cfg_n` | low | clk_cfg |  |
| `rst_ser_n` | low | clk_ser |  |
| `rst_lp_n` | low | clk_lp |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_08.f`
- Top: `ex08_top`
- Run: `make -C jg EX=08` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
