// flist_24.f  -  ex24: Asynchronous FIFO (variant B)
// Paths are relative to RTL/CDC.  Top module: ex24_top

// ---- shared CDC library cells ----
lib/cdc_sync_2ff.sv

// ---- example RTL (leaf first, top last) ----
ex24/rtl/fifo_mem.sv
ex24/rtl/async_fifo.sv
ex24/rtl/ex24_top.sv
