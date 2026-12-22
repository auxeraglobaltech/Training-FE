# ex03 - Peripheral interrupt status/clear registers

A peripheral running on `clk_per` latches four event strobes into sticky
`irq_status` bits. The CPU reads status at offset 0x0, writes 1s to offset 0x0
to clear bits (W1C), and programs a mask at offset 0x4. `irq` goes to the
interrupt controller in the CPU domain.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_per` | 24 MHz | peripheral clock |
| `clk_cpu` | 400 MHz | CPU/APB clock, asynchronous to clk_per |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_per_n` | low | clk_per |  |
| `rst_cpu_n` | low | clk_cpu |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_03.f`
- Top: `ex03_top`
- Run: `make -C jg EX=03` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
