# Reference constraints for ex12 (answer key)
clock clk_host
clock clk_crypto
reset -expression {!rst_host_n !rst_crypto_n}
check_cdc -clock_domain -port {rst_host_n} -clock_signal clk_host
check_cdc -clock_domain -port {rst_crypto_n} -clock_signal clk_crypto
