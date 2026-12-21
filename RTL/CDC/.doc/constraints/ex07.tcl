# Reference constraints for ex07 (answer key)
clock clk_src
clock clk_mon
reset -expression {!rst_src_n !rst_mon_n}
check_cdc -clock_domain -port {rst_src_n} -clock_signal clk_src
check_cdc -clock_domain -port {rst_mon_n} -clock_signal clk_mon
