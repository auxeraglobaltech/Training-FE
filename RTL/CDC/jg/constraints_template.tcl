# exNN/constraints.tcl  -  copy into the example folder and fill in from spec.md
#
# 1. Declare every clock listed in spec.md
clock clk_a
clock clk_b
#
# 2. Declare every reset (active-low resets use '!')
reset -expression {!rst_a_n !rst_b_n}
#
# 3. (optional) Tell JG which domain a primary input belongs to
# check_cdc -clock_domain -port {data_in} -clock_signal clk_a
#
# 4. (optional) Declare quasi-static signals, waivers, etc. only with a
#    written justification. Every waiver must be defended in review.
#
# 5. A top-level reset that is already synchronized to its clock upstream
#    (spec.md lists a clock as its domain) should be declared in that domain,
#    otherwise JG reports every flop as 'no_reset_scheme':
# check_cdc -clock_domain -port {rst_a_n} -clock_signal clk_a
