# Reference constraints for ex18 (answer key)
clock clk_s
clock clk_d
reset -expression {!rst_s_n !rst_d_n}
check_cdc -clock_domain -port {rst_s_n} -clock_signal clk_s
check_cdc -clock_domain -port {rst_d_n} -clock_signal clk_d
