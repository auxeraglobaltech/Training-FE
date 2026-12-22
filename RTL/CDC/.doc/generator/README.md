# Generator for RTL/CDC (trainers only)

Each example's RTL, spec, filelist, reference constraints and answer key come from these scripts.
Answer-key line numbers (`{{L:file:regex}}`) are worked out from the generated RTL, so edit the
**generator**, not the generated files, and then regenerate:

```bash
cd RTL/CDC/.doc/generator
for g in gen_a gen_c gen_d gen_e gen_f gen_g gen_h; do python3 $g.py; done   # gen_h needs ex23 generated first
./run_all.sh $(seq -f %02g 1 37)                                                     # structural JG
PROTO=1 ./run_all.sh 15 16 17 18 19 20 21 23 24 25 26 37                             # protocol JG
PYTHONUTF8=1 python3 finalize.py                                                     # README, index, results in answer keys
```

Groups: a = ex01-08, c = ex09-14, d = ex15-22, e = ex23-26, f = ex27-31, g = ex32-34, h = ex35-37.
