// flist_27.f  -  ex27: Power-on reset distribution for two domains
// Paths are relative to RTL/CDC.  Top module: ex27_top

// ---- shared CDC library cells ----
lib/cdc_reset_sync.sv

// ---- example RTL (leaf first, top last) ----
ex27/rtl/rst_ctrl.sv
ex27/rtl/ex27_top.sv
