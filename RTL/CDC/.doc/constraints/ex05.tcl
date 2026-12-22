# Reference constraints for ex05 (answer key)
clock clk_eng
clock clk_pmu
reset -expression {!rst_eng_n !rst_pmu_n}
check_cdc -clock_domain -port {rst_eng_n} -clock_signal clk_eng
check_cdc -clock_domain -port {rst_pmu_n} -clock_signal clk_pmu
