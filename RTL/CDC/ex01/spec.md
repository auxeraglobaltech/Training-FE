# ex01 - Link-up status into the system domain

A PHY-side monitor declares `link_up` after 255 consecutive aligned cycles.
The system side forwards transmit requests only when the link is up and
flags `link_err` when a request arrives while the link is down.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_phy` | 312.5 MHz | recovered PHY clock |
| `clk_sys` | 200 MHz | system clock, asynchronous to clk_phy |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_phy_n` | low | clk_phy | async assert |
| `rst_sys_n` | low | clk_sys | async assert |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_01.f`
- Top: `ex01_top`
- Run: `make -C jg EX=01` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
