# Reference constraints for ex29 (answer key)
clock clk_cfg
clock clk_acc
reset -expression {!rst_cfg_n !rst_acc_n}
check_cdc -clock_domain -port {rst_cfg_n} -clock_signal clk_cfg
check_cdc -clock_domain -port {rst_acc_n} -clock_signal clk_acc
check_cdc -clock_domain -port {acc_go} -clock_signal clk_acc
