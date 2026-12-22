# Reference constraints for ex36 (answer key)
clock clk_a
clock clk_b
clock clk_c
reset -expression {!rst_a_n !rst_b_n !rst_c_n}
check_cdc -clock_domain -port {rst_a_n} -clock_signal clk_a
check_cdc -clock_domain -port {rst_b_n} -clock_signal clk_b
check_cdc -clock_domain -port {rst_c_n} -clock_signal clk_c
