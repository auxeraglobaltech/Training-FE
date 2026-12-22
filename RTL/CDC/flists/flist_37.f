// flist_37.f  -  ex37: Mini-SoC UART subsystem (capstone)
// Paths are relative to RTL/CDC.  Top module: ex37_top

// ---- shared CDC library cells ----
lib/cdc_sync_2ff.sv
lib/cdc_reset_sync.sv

// ---- example RTL (leaf first, top last) ----
ex37/rtl/tx_fifo_mem.sv
ex37/rtl/tx_fifo.sv
ex37/rtl/soc_rst.sv
ex37/rtl/cpu_regs.sv
ex37/rtl/uart_tx.sv
ex37/rtl/aon_wake.sv
ex37/rtl/ex37_top.sv
