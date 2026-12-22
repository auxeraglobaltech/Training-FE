# Reference constraints for ex21 (answer key)
clock clk_a
clock clk_b
reset -expression {!rst_a_n !rst_b_n}
check_cdc -clock_domain -port {rst_a_n} -clock_signal clk_a
check_cdc -clock_domain -port {rst_b_n} -clock_signal clk_b
check_cdc -clock_domain -port {level_b} -clock_signal clk_b
