# ex37 - Mini-SoC UART subsystem (capstone)

A small UART subsystem:

- **CPU domain:** APB-style registers. 0x00 = TX data (pushes to FIFO), 0x04 = baud
  divisor (may be changed at any time), 0x08 = IRQ enable, 0x0C = arm the wake-up
  logic (write 1), 0x10 = status.
- **IO domain:** UART transmitter, which pops bytes from an async TX FIFO.
- **Always-on domain:** wake-up state machine (32 kHz), armed by the CPU, woken by
  `wake_pin`.
- A single pad reset `por_n` resets everything.

This is the capstone. Find **all** CDC/RDC issues and also say which crossings are
correct. `psel/penable/pwrite/paddr/pwdata` are primary inputs in `clk_cpu`.
`wake_pin` is a primary input in `clk_aon` (already debounced/synchronized).

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_cpu` | 200 MHz |  |
| `clk_io` | 48 MHz | asynchronous |
| `clk_aon` | 32.768 kHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `por_n` | low | async | single pad reset |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_37.f`
- Top: `ex37_top`
- Run: `make -C jg EX=37` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
