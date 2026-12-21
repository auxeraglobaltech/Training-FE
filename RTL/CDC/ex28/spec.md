# ex28 - Reset for a protocol engine

A protocol engine (one-hot FSM + beat counter) runs on `clk_proto`. The system
logic runs on `clk_sys`. Both are reset by the asynchronous pad reset `por_n`.
The one-hot FSM must never have 0 or 2 bits set. `start`/`done` are primary inputs
in `clk_proto`.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_sys` | 100 MHz |  |
| `clk_proto` | 312.5 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `por_n` | low | async | raw pad reset |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_28.f`
- Top: `ex28_top`
- Run: `make -C jg EX=28` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
