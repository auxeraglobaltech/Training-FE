# ex30 - Subsystem soft reset with a shared clock

A subsystem register block can be soft-reset (`rst_sub_n`) at **any time** while the
main logic keeps running. Both share the same clock `clk`. `rst_sub_n` is
asserted asynchronously and de-asserted synchronously to `clk` (it comes from a
reset synchronizer outside this block). `rst_main_n` is only asserted at power-on.
`sub_wr`/`sub_wdata` are primary inputs in `clk`.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk` | 500 MHz | single clock |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_main_n` | low | clk | power-on only |
| `rst_sub_n` | low | clk | soft reset, asserted asynchronously at any time |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_30.f`
- Top: `ex30_top`
- Run: `make -C jg EX=30` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
