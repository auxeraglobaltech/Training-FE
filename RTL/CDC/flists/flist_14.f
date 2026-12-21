// flist_14.f  -  ex14: Timestamp transfer using a Gray-coded counter
// Paths are relative to RTL/CDC.  Top module: ex14_top

// ---- shared CDC library cells ----
lib/cdc_sync_2ff.sv

// ---- example RTL (leaf first, top last) ----
ex14/rtl/gray_counter.sv
ex14/rtl/ex14_top.sv
