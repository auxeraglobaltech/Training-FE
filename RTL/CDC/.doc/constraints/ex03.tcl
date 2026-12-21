# Reference constraints for ex03 (answer key)
clock clk_per
clock clk_cpu
reset -expression {!rst_per_n !rst_cpu_n}
check_cdc -clock_domain -port {rst_per_n} -clock_signal clk_per
check_cdc -clock_domain -port {rst_cpu_n} -clock_signal clk_cpu
