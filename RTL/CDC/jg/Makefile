# JasperGold CDC runner for RTL/CDC training examples
#   make EX=05            batch run, report in out/ex05/
#   make EX=05 GUI=1      open the JasperGold GUI after the checks
#   make EX=05 PROTO=1    also prove the CDC protocol checks (formal)
#   make EX=05 CONSTR=../.doc/constraints/ex05.tcl   (path relative to RTL/CDC; trainers only)
JG  ?= jg
EX  ?=
GUI ?= 0
PROTO ?= 0

ifeq ($(GUI),1)
  JG_MODE :=
else
  JG_MODE := -batch
endif

run:
	@test -n "$(EX)" || (echo "Usage: make EX=NN [GUI=1]"; exit 1)
	mkdir -p out/ex$(EX)
	cd out/ex$(EX) && CDC_ROOT=$(abspath ..) EX=$(EX) GUI=$(GUI) PROTO=$(PROTO) $(if $(CONSTR),CONSTR=$(CONSTR)) \
	  $(JG) -cdc $(JG_MODE) -proj jgproject $(abspath run_cdc.tcl) | tee jg.log

clean:
	rm -rf out
.PHONY: run clean
