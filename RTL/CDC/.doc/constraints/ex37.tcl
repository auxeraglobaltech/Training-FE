# Reference constraints for ex37 (answer key)
clock clk_cpu
clock clk_io
clock clk_aon
reset -expression {!por_n}
check_cdc -clock_domain -port {psel penable pwrite paddr pwdata} -clock_signal clk_cpu
check_cdc -clock_domain -port {wake_pin} -clock_signal clk_aon
check_cdc -scheme -add fifo -module tx_fifo -map {{wfull wfull} {rempty rempty} {winc winc} {rinc rinc} {wptr wgray} {rptr rgray} {wdata wdata} {rdata rdata}}
check_cdc -check -rule -set {{ignore_non_resettable_flop true}}
