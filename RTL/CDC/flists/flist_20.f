// flist_20.f  -  ex20: Coefficient update using a synchronized load strobe
// Paths are relative to RTL/CDC.  Top module: ex20_top

// ---- shared CDC library cells ----
lib/cdc_sync_2ff.sv

// ---- example RTL (leaf first, top last) ----
ex20/rtl/coef_tx.sv
ex20/rtl/coef_rx.sv
ex20/rtl/ex20_top.sv
