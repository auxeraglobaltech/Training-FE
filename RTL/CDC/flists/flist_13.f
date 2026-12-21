// flist_13.f  -  ex13: Shared enable for two consumer blocks
// Paths are relative to RTL/CDC.  Top module: ex13_top

// ---- shared CDC library cells ----
lib/cdc_sync_2ff.sv

// ---- example RTL (leaf first, top last) ----
ex13/rtl/consumer.sv
ex13/rtl/ex13_top.sv
