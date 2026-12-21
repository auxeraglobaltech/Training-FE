# Reference constraints for ex28 (answer key)
clock clk_sys
clock clk_proto
reset -expression {!por_n}
check_cdc -clock_domain -port {start done} -clock_signal clk_proto
