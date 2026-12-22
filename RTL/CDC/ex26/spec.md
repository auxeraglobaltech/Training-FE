# ex26 - Asynchronous FIFO (variant D)

An 8-entry, 16-bit asynchronous FIFO (classic Cummings-style architecture) moves
a data stream from `wclk` to `rclk`. The writer obeys `wfull` and the reader obeys
`rempty`. Data must arrive in order, without loss, duplication or corruption,
for **any** frequency ratio.

The memory read port is registered (1-cycle read latency hidden by prefetch).

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `wclk` | 300 MHz | writer |
| `rclk` | 133 MHz | reader, asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `wrst_n` | low | wclk |  |
| `rrst_n` | low | rclk |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_26.f`
- Top: `ex26_top`
- Run: `make -C jg EX=26` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
