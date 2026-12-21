# Reference constraints for ex22 (answer key)
clock clk_bus
clock clk_tmr
reset -expression {!rst_bus_n !rst_tmr_n}
check_cdc -clock_domain -port {rst_bus_n} -clock_signal clk_bus
check_cdc -clock_domain -port {rst_tmr_n} -clock_signal clk_tmr
