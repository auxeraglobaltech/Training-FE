# Reference constraints for ex08 (answer key)
clock clk_cfg
clock clk_ser
clock clk_lp
reset -expression {!rst_cfg_n !rst_ser_n !rst_lp_n}
check_cdc -clock_domain -port {rst_cfg_n} -clock_signal clk_cfg
check_cdc -clock_domain -port {rst_ser_n} -clock_signal clk_ser
check_cdc -clock_domain -port {rst_lp_n} -clock_signal clk_lp
# par_data is a primary input already in the clk_ser domain
check_cdc -clock_domain -port {par_data} -clock_signal clk_ser
