# Reference constraints for ex32 (answer key)
clock clk_cfg
clock clk_a
clock clk_b
reset -expression {!rst_cfg_n !rst_core_n}
check_cdc -clock_domain -port {rst_cfg_n} -clock_signal clk_cfg
