# Reference constraints for ex10 (answer key)
clock clk_ev
clock clk_mon
reset -expression {!rst_ev_n !rst_mon_n}
check_cdc -clock_domain -port {rst_ev_n} -clock_signal clk_ev
check_cdc -clock_domain -port {rst_mon_n} -clock_signal clk_mon
