// flist_31.f  -  ex31: Status synchronizer inside a retention domain
// Paths are relative to RTL/CDC.  Top module: ex31_top

// ---- shared CDC library cells ----
lib/cdc_sync_2ff.sv

// ---- example RTL (leaf first, top last) ----
ex31/rtl/stat_bridge.sv
ex31/rtl/ex31_top.sv
