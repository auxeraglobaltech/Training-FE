// flist_07.f  -  ex07: Error flag sent to a safety monitor
// Paths are relative to RTL/CDC.  Top module: ex07_top

// ---- shared CDC library cells ----
lib/cdc_sync_2ff.sv

// ---- example RTL (leaf first, top last) ----
ex07/rtl/err_collect.sv
ex07/rtl/mixed_edge_sync.sv
ex07/rtl/ex07_top.sv
