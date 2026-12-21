# Reference constraints for ex04 (answer key)
clock clk_dma
clock clk_cpu
reset -expression {!rst_dma_n !rst_cpu_n}
check_cdc -clock_domain -port {rst_dma_n} -clock_signal clk_dma
check_cdc -clock_domain -port {rst_cpu_n} -clock_signal clk_cpu
