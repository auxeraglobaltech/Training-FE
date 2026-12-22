# ex09 - Operating-mode bus for a codec

Firmware selects one of four one-hot operating modes. The codec must switch
cleanly from one legal mode to the next. If it ever observes an illegal
encoding it raises `illegal_mode`, which is treated as a fatal hardware error.
Firmware may change the mode at any time.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_ctl` | 100 MHz |  |
| `clk_codec` | 147.456 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_ctl_n` | low | clk_ctl |  |
| `rst_codec_n` | low | clk_codec |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_09.f`
- Top: `ex09_top`
- Run: `make -C jg EX=09` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
