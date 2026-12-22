#!/usr/bin/env python3
"""Static check of the lab 7 UVM bench with pyslang (pip install pyslang).

Used where UVM cannot be simulated (Verilator cannot parse the UVM library).
It elaborates uvm_pkg + the lab 7 files and fails only on errors in the lab
files; errors inside the vendor UVM sources are counted and reported, not fatal.
Usage: python3 lint_lab7.py <path to uvm src directory containing uvm_pkg.sv>
"""
import os
import sys
from pyslang import driver

uvm = os.path.realpath(sys.argv[1]) if len(sys.argv) > 1 else ""
if not uvm:
    sys.exit("usage: lint_lab7.py <uvm src dir>")
files = [f"{uvm}/uvm_pkg.sv", "macsec_pkg.sv", "macsec_rx_dut.sv",
         "macsec_uvm_pkg.sv", "lab7_tb.sv"]
d = driver.Driver()
d.addStandardArgs()
cmd = f"slang -I {uvm} " + " ".join(files) + " --top lab7_tb --error-limit 1000"
if not (d.parseCommandLine(cmd, driver.CommandLineOptions()) and d.processOptions()
        and d.parseAllSources()):
    sys.exit("pyslang: could not read the sources")
comp = d.createCompilation()
sm = comp.sourceManager
errs = [x for x in comp.getAllDiagnostics() if x.isError()]
mine = [x for x in errs if not os.path.realpath(str(sm.getFileName(x.location))).startswith(uvm)]
print(f"pyslang: {len(mine)} error(s) in lab 7 files, "
      f"{len(errs) - len(mine)} inside the UVM library (ignored)")
for x in mine[:20]:
    print(f"  {sm.getFileName(x.location)}:{sm.getLineNumber(x.location)} code {x.code}")
sys.exit(1 if mine else 0)
