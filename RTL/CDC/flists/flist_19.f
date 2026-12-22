// flist_19.f  -  ex19: Sample-rate update handshake
// Paths are relative to RTL/CDC.  Top module: ex19_top

// ---- shared CDC library cells ----
lib/cdc_sync_2ff.sv

// ---- example RTL (leaf first, top last) ----
ex19/rtl/rate_src.sv
ex19/rtl/rate_dst.sv
ex19/rtl/ex19_top.sv
