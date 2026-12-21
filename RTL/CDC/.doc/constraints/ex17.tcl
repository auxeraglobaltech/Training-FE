# Reference constraints for ex17 (answer key)
clock clk_eg
clock clk_core
reset -expression {!rst_eg_n !rst_core_n}
check_cdc -clock_domain -port {rst_eg_n} -clock_signal clk_eg
check_cdc -clock_domain -port {rst_core_n} -clock_signal clk_core
