# Reference constraints for ex14 (answer key)
clock clk_ts
clock clk_log
reset -expression {!rst_ts_n !rst_log_n}
check_cdc -clock_domain -port {rst_ts_n} -clock_signal clk_ts
check_cdc -clock_domain -port {rst_log_n} -clock_signal clk_log
# The crossing bus is Gray-coded at the source (tool proves it with -signal_config -prove)
check_cdc -signal_config -add_gray_code {u_cnt.gray_q}
