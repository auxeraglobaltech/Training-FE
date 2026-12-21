// flist_36.f  -  ex36: Three-domain job pipeline
// Paths are relative to RTL/CDC.  Top module: ex36_top

// ---- shared CDC library cells ----
lib/cdc_sync_2ff.sv

// ---- example RTL (leaf first, top last) ----
ex36/rtl/blk_a.sv
ex36/rtl/blk_b.sv
ex36/rtl/blk_c.sv
ex36/rtl/ex36_top.sv
