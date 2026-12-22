# MACsec course labs
#
#   make lab1 ... lab7        one lab            (SIM=xcelium is the default)
#   make lab7 BUG=3           lab 7 with planted bug 3 (0 = clean DUT)
#   make lab7_bugs            clean DUT must PASS, bugs 1..8 must each FAIL
#   make xcheck               gcm_ctr / gcm_tag against Python 'cryptography'
#   make all                  everything above
#   make explorer             page RX explorer against macsec_rx_model
#   make page                 rebuild macsec-7-day-training.html from the logs
#   make all SIM=verilator    labs 1-6 and xcheck in Verilator; lab 7 is
#                             linted with pyslang (Verilator cannot run UVM)
#   make clean
#
# Options: SEED=n (default 1), BUG=n (lab 7 only).
# Logs go to build/<sim>/<lab>.log. Each target fails if the lab fails.

SIM       ?= xcelium
SEED      ?= 1
BUG       ?= 0
XRUN      ?= xrun
VERILATOR ?= $(shell command -v verilator 2>/dev/null || command -v verilator-cli 2>/dev/null)
PYTHON    ?= python3
# UVM sources for the pyslang check: taken from the Xcelium install if xrun is on PATH
UVM_SRC   ?= $(realpath $(dir $(shell command -v xrun 2>/dev/null))../methodology/UVM/CDNS-1.2/sv/src)

B   := build/$(SIM)
PKG := macsec_pkg.sv

# The pip build of Verilator 5.38 leaves the precompiled-header include flag
# empty, which breaks some builds; "-include" is the normal gcc value.
VFLAGS := --binary --timing -j 4 -Wno-fatal -Wno-lint -Wno-style \
          -CFLAGS -fcoroutines -MAKEFLAGS "CFG_CXXFLAGS_PCH_I=-include"

# A lab fails on a non-zero exit or on any of these lines in its log
FAIL_RE := 'FAIL|\*E,|\*F,|%Error|%Fatal|mismatch|lost frames'

lab1: L := lab1_eth_frame
lab2: L := lab2_axis
lab3: L := lab3_gcm
lab4: L := lab4_protect
lab5: L := lab5_rx_validate
lab6: L := lab6_rekey_xpn

.PHONY: lab1 lab2 lab3 lab4 lab5 lab6 lab7 lab7_bugs xcheck lint explorer page all clean

lab1 lab2 lab3 lab4 lab5 lab6:
	@mkdir -p $(B)
ifeq ($(SIM),verilator)
	@$(VERILATOR) $(VFLAGS) --top-module $(L) --Mdir $(B)/$(L) $(PKG) $(L).sv > $(B)/$(L).build.log 2>&1 \
	  || (tail -20 $(B)/$(L).build.log; exit 1)
	@$(B)/$(L)/V$(L) +verilator+seed+$(SEED) > $(B)/$(L).log 2>&1; \
	  rc=$$?; cat $(B)/$(L).log; \
	  if [ $$rc -ne 0 ] || grep -qE $(FAIL_RE) $(B)/$(L).log; then echo "*** $(L) FAILED"; exit 1; fi
else
	@$(XRUN) -sv -q -nocopyright -svseed $(SEED) -xmlibdirname $(B)/$(L).d -l $(B)/$(L).log \
	  $(PKG) $(L).sv > /dev/null 2>&1; rc=$$?; \
	  grep -vE '^(xrun|TOOL|\s)' $(B)/$(L).log | grep -vE 'LVLFNC|VARIST|TSNSPK|^file:|^\tmodule|errors: 0'; \
	  if [ $$rc -ne 0 ] || grep -qE $(FAIL_RE) $(B)/$(L).log; then echo "*** $(L) FAILED"; exit 1; fi
endif
	@echo "=== $@ ($(L)) passed in $(SIM)"

lab7:
	@mkdir -p $(B)
ifeq ($(SIM),verilator)
	@echo "lab7: UVM does not run in Verilator; checking it with pyslang instead"
	@$(MAKE) --no-print-directory lint
else
	@$(XRUN) -uvm -sv -q -nocopyright -svseed $(SEED) -coverage functional -covoverwrite \
	  -covworkdir $(B)/cov -xmlibdirname $(B)/lab7.d -l $(B)/lab7_bug$(BUG).log \
	  $(PKG) macsec_rx_dut.sv macsec_uvm_pkg.sv lab7_tb.sv +BUG=$(BUG) > /dev/null 2>&1; \
	  grep -E 'UVM_ERROR macsec|\[TEST\]|\[SB\]|\[COV\]|R_[A-Z]+ +[0-9]|LAB7 RESULT' $(B)/lab7_bug$(BUG).log | head -60; \
	  grep -q 'LAB7 RESULT: PASS' $(B)/lab7_bug$(BUG).log
endif

# The bug hunt as a regression: 0 must pass, 1..8 must each be caught
lab7_bugs:
	@if [ "$(SIM)" = verilator ]; then $(MAKE) --no-print-directory lint; exit $$?; fi; \
	 mkdir -p $(B); bad=0; \
	 for b in 0 1 2 3 4 5 6 7 8; do \
	   $(XRUN) -uvm -sv -q -nocopyright -svseed $(SEED) -xmlibdirname $(B)/lab7.d \
	     -l $(B)/lab7_bug$$b.log $(PKG) macsec_rx_dut.sv macsec_uvm_pkg.sv lab7_tb.sv +BUG=$$b > /dev/null 2>&1; \
	   r=$$(grep -o 'LAB7 RESULT: [A-Z]* ([0-9]* error(s))' $(B)/lab7_bug$$b.log); \
	   if [ $$b -eq 0 ]; then want=PASS; else want=FAIL; fi; \
	   case "$$r" in *$$want*) ok=ok;; *) ok="UNEXPECTED"; bad=1;; esac; \
	   printf "BUG=%d  %-34s expected %s  %s\n" $$b "$$r" $$want $$ok; \
	 done; exit $$bad

xcheck:
	@mkdir -p $(B)
	@$(PYTHON) xcheck/gen_gcm_vectors.py
ifeq ($(SIM),verilator)
	@$(VERILATOR) $(VFLAGS) +incdir+xcheck --top-module gcm_xcheck --Mdir $(B)/gcm_xcheck \
	  $(PKG) xcheck/gcm_xcheck.sv > $(B)/gcm_xcheck.build.log 2>&1 || (tail -20 $(B)/gcm_xcheck.build.log; exit 1)
	@$(B)/gcm_xcheck/Vgcm_xcheck > $(B)/gcm_xcheck.log 2>&1; rc=$$?; cat $(B)/gcm_xcheck.log; \
	  if [ $$rc -ne 0 ] || grep -qE $(FAIL_RE) $(B)/gcm_xcheck.log; then echo "*** xcheck FAILED"; exit 1; fi
else
	@$(XRUN) -sv -q -nocopyright +incdir+xcheck -xmlibdirname $(B)/gcm_xcheck.d -l $(B)/gcm_xcheck.log \
	  $(PKG) xcheck/gcm_xcheck.sv > /dev/null 2>&1; rc=$$?; grep -E 'vectors|FAIL' $(B)/gcm_xcheck.log; \
	  if [ $$rc -ne 0 ] || grep -qE $(FAIL_RE) $(B)/gcm_xcheck.log; then echo "*** xcheck FAILED"; exit 1; fi
endif

# The page's RX decision explorer must agree with macsec_rx_model on every combination
explorer:
	@mkdir -p build/xcelium
	@$(XRUN) -sv -q -nocopyright -xmlibdirname build/xcelium/rxe.d -l build/xcelium/rx_explorer.log \
	  $(PKG) tools/rx_explorer_check.sv > /dev/null 2>&1
	@node tools/check_rx_explorer.js build/xcelium/rx_explorer.log

# Rebuild the course page from the lab files and the Xcelium logs (run make all first)
page:
	@$(PYTHON) tools/build_page.py

lint:
	@test -f "$(UVM_SRC)/uvm_pkg.sv" || (echo "lint: set UVM_SRC to a directory with uvm_pkg.sv"; exit 1)
	@$(PYTHON) lint_lab7.py $(UVM_SRC)

all: lab1 lab2 lab3 lab4 lab5 lab6 xcheck lab7 lab7_bugs
	@if [ "$(SIM)" = xcelium ]; then $(MAKE) --no-print-directory explorer; fi
	@echo "=== all labs passed in $(SIM)"

clean:
	rm -rf build xrun.history xrun.log xcelium.d
