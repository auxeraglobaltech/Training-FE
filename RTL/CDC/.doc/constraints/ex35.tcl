# Reference constraints for ex35 (answer key)
clock clk_cfg
clock clk_dp
reset -expression {!rst_cfg_n !rst_dp_n}
check_cdc -clock_domain -port {rst_cfg_n} -clock_signal clk_cfg
check_cdc -clock_domain -port {rst_dp_n} -clock_signal clk_dp
check_cdc -clock_domain -port {in_valid in_data} -clock_signal clk_dp
# cfg_offset / cfg_shift only change while dp_enable == 0 (hardware-enforced)
check_cdc -signal_config -add_static {cfg_offset cfg_shift}
