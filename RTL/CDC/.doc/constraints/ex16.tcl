# Reference constraints for ex16 (answer key)
clock clk_mb
clock clk_core
reset -expression {!rst_mb_n !rst_core_n}
check_cdc -clock_domain -port {rst_mb_n} -clock_signal clk_mb
check_cdc -clock_domain -port {rst_core_n} -clock_signal clk_core
# Spec: software rings at most once every 10 clk_mb cycles (needed for PROTO=1)
assume -env -name ring_spacing {@(posedge clk_mb) ring |=> !ring [*9]}
