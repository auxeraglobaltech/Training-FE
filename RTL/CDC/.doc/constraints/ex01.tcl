# Reference constraints for ex01 (answer key)
clock clk_phy
clock clk_sys
reset -expression {!rst_phy_n !rst_sys_n}
check_cdc -clock_domain -port {rst_phy_n} -clock_signal clk_phy
check_cdc -clock_domain -port {rst_sys_n} -clock_signal clk_sys
