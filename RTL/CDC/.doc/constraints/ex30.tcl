# Reference constraints for ex30 (answer key)
clock clk
reset -expression {!rst_main_n !rst_sub_n}
check_cdc -clock_domain -port {rst_main_n} -clock_signal clk
check_cdc -clock_domain -port {rst_sub_n} -clock_signal clk
check_cdc -clock_domain -port {sub_wr sub_wdata} -clock_signal clk
