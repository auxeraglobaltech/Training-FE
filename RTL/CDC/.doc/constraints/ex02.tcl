# Reference constraints for ex02 (answer key)
clock clk_cfg
clock clk_dsp
reset -expression {!rst_cfg_n !rst_dsp_n}
check_cdc -clock_domain -port {rst_cfg_n} -clock_signal clk_cfg
check_cdc -clock_domain -port {rst_dsp_n} -clock_signal clk_dsp
