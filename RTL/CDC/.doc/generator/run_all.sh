#!/bin/bash
# usage: [PROTO=1] run_all.sh 01 02 ...  -> JG with reference constraints; results copied to scratch
export PATH=/man-vol1/tools/install/jasper_2019.12/bin:$PATH
R=$(cd $(dirname $0) && pwd)/results${PROTO:+_p}
mkdir -p $R
cd $(dirname $0)/../..
for e in "$@"; do
  rm -rf jg/out/ex$e
  make -s -C jg EX=$e PROTO=${PROTO:-0} CONSTR=.doc/constraints/ex$e.tcl >/dev/null 2>&1
  cp jg/out/ex$e/jg.log $R/ex$e.log 2>/dev/null
  cp jg/out/ex$e/violations.csv $R/ex$e.csv 2>/dev/null || rm -f $R/ex$e.csv
  cp jg/out/ex$e/protocol.txt $R/ex$e.proto 2>/dev/null
  echo "== ex$e"
  grep -E '^ERROR' $R/ex$e.log | head -5
  [ -f $R/ex$e.csv ] && tail -n +2 $R/ex$e.csv | cut -d, -f1,4,5 || echo "NO CSV"
done
