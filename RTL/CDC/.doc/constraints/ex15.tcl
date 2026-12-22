# Reference constraints for ex15 (answer key)
clock clk_net
clock clk_stat
reset -expression {!rst_net_n !rst_stat_n}
check_cdc -clock_domain -port {rst_net_n} -clock_signal clk_net
check_cdc -clock_domain -port {rst_stat_n} -clock_signal clk_stat
