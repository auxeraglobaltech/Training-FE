# Reference constraints for ex25 (answer key)
clock wclk
clock rclk
reset -expression {!wrst_n !rrst_n}
check_cdc -clock_domain -port {wrst_n} -clock_signal wclk
check_cdc -clock_domain -port {rrst_n} -clock_signal rclk
# FIFO ports belong to their side of the FIFO
check_cdc -clock_domain -port {winc wdata wfull} -clock_signal wclk
check_cdc -clock_domain -port {rinc rdata rempty} -clock_signal rclk
# Declare the FIFO so JG checks it as a FIFO (memory read path qualified by pointers)
check_cdc -scheme -add fifo -module async_fifo -map {{wfull wfull} {rempty rempty} {winc winc} {rinc rinc} {wptr wgray} {rptr rgray} {wdata wdata} {rdata rdata}}
# Spec: writer obeys wfull, reader obeys rempty (needed for PROTO=1)
assume -env -name no_push_full {@(posedge wclk) wfull |-> !winc}
assume -env -name no_pop_empty {@(posedge rclk) rempty |-> !rinc}
# FIFO storage has no reset by design (data, not control)
check_cdc -check -rule -set {{ignore_non_resettable_flop true}}
