# Reference constraints for ex27 (answer key)
clock clk_a
clock clk_b
reset -expression {!por_n}
check_cdc -clock_domain -port {go} -clock_signal clk_a
