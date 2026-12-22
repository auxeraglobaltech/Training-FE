# Reference constraints for ex34 (answer key)
clock clk
clock clk_pmu
reset -expression {!rst_n !rst_pmu_n}
check_cdc -clock_domain -port {rst_n} -clock_signal clk
check_cdc -clock_domain -port {rst_pmu_n} -clock_signal clk_pmu
check_cdc -clock_domain -port {eng_busy} -clock_signal clk
check_cdc -signal_config -add_constant {{test_en 0}}
