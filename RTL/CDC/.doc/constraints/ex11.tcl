# Reference constraints for ex11 (answer key)
clock clk_w
clock clk_r
reset -expression {!rst_w_n !rst_r_n}
check_cdc -clock_domain -port {rst_w_n} -clock_signal clk_w
check_cdc -clock_domain -port {rst_r_n} -clock_signal clk_r
