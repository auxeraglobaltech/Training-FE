# Reference constraints for ex31 (answer key)
clock clk_a
clock clk_b
reset -expression {!rst_a_n !por_b_n}
check_cdc -clock_domain -port {rst_a_n} -clock_signal clk_a
