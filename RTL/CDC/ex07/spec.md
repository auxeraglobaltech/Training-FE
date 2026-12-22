# ex07 - Error flag sent to a safety monitor

A functional block collects sticky ECC and parity error flags. An independent
safety monitor on its own clock must see both flags and raise `safe_state_req`
or `parity_alarm`.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_src` | 1 GHz | functional clock |
| `clk_mon` | 100 MHz | safety-monitor clock, independent oscillator |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_src_n` | low | clk_src |  |
| `rst_mon_n` | low | clk_mon |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_07.f`
- Top: `ex07_top`
- Run: `make -C jg EX=07` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
