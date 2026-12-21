// flist_18.f  -  ex18: Configuration word transfer with 4-phase handshake
// Paths are relative to RTL/CDC.  Top module: ex18_top

// ---- shared CDC library cells ----
lib/cdc_sync_2ff.sv

// ---- example RTL (leaf first, top last) ----
ex18/rtl/hs_src.sv
ex18/rtl/hs_dst.sv
ex18/rtl/ex18_top.sv
