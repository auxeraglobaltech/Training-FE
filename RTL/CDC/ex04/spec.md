# ex04 - DMA busy flag polled by the CPU

A DMA engine raises `dma_busy` while a transfer is in progress. The CPU side
accepts a new kick only when the DMA is not busy.

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_dma` | 533 MHz | DMA clock |
| `clk_cpu` | 800 MHz | CPU clock, asynchronous to clk_dma |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_dma_n` | low | clk_dma |  |
| `rst_cpu_n` | low | clk_cpu |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_04.f`
- Top: `ex04_top`
- Run: `make -C jg EX=04` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
