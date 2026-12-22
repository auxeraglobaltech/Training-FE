# ex12 - Two-flag start condition for a crypto core

The host loads a key and a message (in either order, possibly in the **same
cycle**) and clears both flags together when the job completes. The crypto core
starts exactly **once** when it sees both flags set. While a job is running it must
never see "key present, message absent".

## Clocks

| Clock | Nominal frequency | Notes |
|---|---|---|
| `clk_host` | 200 MHz |  |
| `clk_crypto` | 350 MHz | asynchronous |

## Resets

| Reset | Active | Domain | Notes |
|---|---|---|---|
| `rst_host_n` | low | clk_host |  |
| `rst_crypto_n` | low | clk_crypto |  |

A reset listed with a clock as its domain is already synchronized to that clock (async assert, sync de-assert) **outside** this block. A reset listed as `async` is a raw asynchronous reset.

## Build

- Filelist: `flists/flist_12.f`
- Top: `ex12_top`
- Run: `make -C jg EX=12` (see top-level README)

## Your task

1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).
2. Run JasperGold CDC and go through **every** violation.
3. For each one decide: real bug, or needs a constraint/waiver? Justify it.
4. For each real bug, write the failure scenario and a fix.
5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.
