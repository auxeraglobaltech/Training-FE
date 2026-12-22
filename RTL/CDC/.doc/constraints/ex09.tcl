# Reference constraints for ex09 (answer key)
clock clk_ctl
clock clk_codec
reset -expression {!rst_ctl_n !rst_codec_n}
check_cdc -clock_domain -port {rst_ctl_n} -clock_signal clk_ctl
check_cdc -clock_domain -port {rst_codec_n} -clock_signal clk_codec
