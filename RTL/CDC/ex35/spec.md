# ex35 - Boot-time configuration of a filter datapath

Firmware configures `cfg_offset` and `cfg_shift` and **then** sets `dp_enable`.
The hardware itself blocks writes to offset/shift while `dp_enable` is 1. To change
the configuration, firmware clears `dp_enable`, waits at least 1 us, reprograms,
and sets it again. `in_valid`/`in_data` are primary inputs in `clk_dp`.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_cfg` | 100 MHz |  |
| `clk_dp` | 600 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_cfg_n` | low | clk_cfg |  |
| `rst_dp_n` | low | clk_dp |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_35.f`
- Top: `ex35_top`
- Run: `make -C jg EX=35` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
