# ============================================================================
#  jg/run_cdc.tcl  -  JasperGold CDC flow for one training example
#
#  Usage (from RTL/CDC):   make -C jg EX=05            (batch)
#                          make -C jg EX=05 GUI=1      (interactive)
#  Env:  CDC_ROOT path to RTL/CDC (the Makefile sets it)
#        EX      example number, two digits (required)
#        CONSTR  constraints file (default: exNN/constraints.tcl)
#        OUTDIR  report directory  (default: jg/out/exNN)
#        PROTO   1 = also generate and formally prove the CDC protocol checks
#                    (catches pulse-width / data-stability / handshake bugs that
#                     structural CDC cannot see)
# ============================================================================
set cdc_root [expr {[info exists ::env(CDC_ROOT)] ? $::env(CDC_ROOT) : [pwd]}]
cd $cdc_root

if {![info exists ::env(EX)]} { error "Set EX=<NN>, e.g. EX=05" }
set ex     [format %02d [scan $::env(EX) %d]]
set top    "ex${ex}_top"
set flist  "flists/flist_${ex}.f"
set constr [expr {[info exists ::env(CONSTR)] ? $::env(CONSTR) : "ex${ex}/constraints.tcl"}]
set outdir [expr {[info exists ::env(OUTDIR)] ? $::env(OUTDIR) : "$cdc_root/jg/out/ex${ex}"}]
file mkdir $outdir

clear -all
analyze -sv12 -f $flist
elaborate -top $top

if {![file exists $constr]} {
  error "Constraints file '$constr' not found. Write it from ex${ex}/spec.md (see jg/constraints_template.tcl)."
}
source $constr

check_cdc -clock_domain -find
check_cdc -pair -find
check_cdc -scheme -find
check_cdc -group -find
check_cdc -reset -find

if {[info exists ::env(PROTO)] && $::env(PROTO)} {
  check_cdc -protocol_check -generate
  set_prove_time_limit 300s
  check_cdc -protocol_check -prove
  puts "\n==== CDC protocol checks for $top ===="
  set fh [open $outdir/protocol.txt w]
  foreach p [get_property_list -include {type assert} -task {<CDC_scheme_properties>}] {
    set line "[get_property_info $p -list status]  $p"
    puts $line
    puts $fh $line
  }
  close $fh
}

check_cdc -report violations -file $outdir/violations.csv -force
puts "\n==== CDC violations for $top ===="
foreach v [check_cdc -list violations] { puts $v }
puts "Report written to $outdir/violations.csv"

if {![info exists ::env(GUI)] || !$::env(GUI)} { exit -force }
