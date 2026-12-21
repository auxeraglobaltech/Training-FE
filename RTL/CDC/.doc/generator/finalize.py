"""Write README.md, .doc/index.md and insert observed JG results into answer keys."""
import csv, glob, json, os, re
from gen_common import ROOT, META

HERE = os.path.dirname(os.path.abspath(__file__))
RES, RES_P = os.path.join(HERE, 'results'), os.path.join(HERE, 'results_p')
PROTO_SET = {15, 16, 17, 18, 19, 20, 21, 23, 24, 25, 26, 37}

GROUPS = [
    (1, 3, 'A', 'Basic crossings'),
    (4, 8, 'B', 'Synchronizer structure'),
    (9, 14, 'C', 'Multi-bit data'),
    (15, 22, 'D', 'Pulses, handshakes and qualified data'),
    (23, 26, 'E', 'Asynchronous FIFOs'),
    (27, 31, 'F', 'Resets and reset-domain crossings'),
    (32, 34, 'G', 'Clock muxing and gating'),
    (35, 37, 'H', 'Constraints, integration and capstone'),
]

metas = sorted((json.load(open(f)) for f in glob.glob(f'{META}/ex*.json')), key=lambda m: m['num'])


def group_of(n):
    for lo, hi, g, name in GROUPS:
        if lo <= n <= hi:
            return g, name


def read_csv(path):
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return list(csv.DictReader(f))


def table(rows):
    out = ['| Violation | Tag | Severity | Source -> Destination |', '|---|---|---|---|']
    for r in rows:
        src = r.get('Source Unit') or r.get('Source Reset') or ''
        dst = r.get('Destination Unit') or r.get('Occurrence') or ''
        out.append(f"| `{r['Violation Key']}` | {r['TAG']} | {r['Severity']} | `{src}` -> `{dst}` |")
    return out


# ---- per-example JG results --------------------------------------------------
summary = {}
for m in metas:
    tag, n = m['tag'], m['num']
    rows = read_csv(f'{RES}/{tag}.csv')
    lines = ['', '---', '', '## Observed JasperGold 2019.12 results (reference constraints)', '',
             f'Command: `make -C jg EX={n:02d} CONSTR=.doc/constraints/{tag}.tcl`', '']
    if rows is None:
        lines.append('_No result recorded._')
        nerr = None
    elif not rows:
        lines.append('**Structural run: 0 violations.**')
        nerr = 0
    else:
        nerr = sum(1 for r in rows if r['Severity'] in ('Error', 'Fatal'))
        lines.append(f'**Structural run: {len(rows)} violation(s), {nerr} error(s).**')
        lines.append('')
        lines += table(rows)
    np_ = None
    if n in PROTO_SET:
        prow = read_csv(f'{RES_P}/{tag}.csv')
        lines += ['', f'Protocol run (`PROTO=1`, formal proof of generated CDC protocol checks):', '']
        if prow is None:
            lines.append('_No protocol result recorded._')
        else:
            extra = [r for r in prow if r['Violation Key'] not in {x['Violation Key'] for x in (rows or [])}]
            np_ = len(extra)
            if not extra:
                lines.append('**No additional protocol violations.**')
            else:
                lines += table(extra)
        if os.path.exists(f'{RES_P}/{tag}.proto'):
            lines += ['', 'Protocol property status:', '', '```']
            lines += [l.strip() for l in open(f'{RES_P}/{tag}.proto') if l.strip()]
            lines += ['```']
    summary[tag] = (len(rows) if rows is not None else None, nerr, np_)
    doc = f'{ROOT}/.doc/{tag}.md'
    txt = open(doc).read()
    txt = re.sub(r'\n<!-- JG-RESULTS -->.*', '', txt, flags=re.S)
    txt += '\n<!-- JG-RESULTS -->\n' + '\n'.join(lines) + '\n'
    open(doc, 'w').write(txt)

# ---- .doc/index.md -----------------------------------------------------------
idx = ['# CDC training examples - answer-key index', '',
       '> **Trainers only.** This folder is the answer key. Don\'t hand it to trainees.', '',
       f'{len(metas)} examples: {sum(1 for m in metas if not m["clean"])} buggy, '
       f'{sum(1 for m in metas if m["clean"])} clean, '
       f'{sum(len(m["issues"]) for m in metas if not m["clean"])} planted issues in total.', '',
       '"JG" counts are from the structural run with the reference constraints in '
       '`.doc/constraints/`. "+P" = extra violations found only with `PROTO=1`.', '',
       '| Ex | Group | Verdict | Planted issue(s) | JG viol. (errors) | +P |', '|---|---|---|---|---|---|']
for m in metas:
    g, _ = group_of(m['num'])
    tot, nerr, np_ = summary[m['tag']]
    jg = '-' if tot is None else f'{tot} ({nerr})'
    verdict = 'CLEAN' if m['clean'] else 'BUGGY'
    idx.append(f"| [{m['tag']}]({m['tag']}.md) | {g} | {verdict} | " + '<br>'.join(m['issues']) +
               f" | {jg} | {'' if np_ is None else np_} |")
idx += ['', '## Issue categories covered', '']
cats = [
    ('Missing synchronizer (1-bit / bus / both directions)', 'ex01, ex02, ex03, ex36, ex37'),
    ('Single-flop / insufficient synchronizer', 'ex04, ex31, ex37'),
    ('Combinational logic before synchronizer (glitch)', 'ex05, ex11, ex36'),
    ('Logic between / fanout from synchronizer stages', 'ex06'),
    ('Synchronizer on wrong clock / mixed edges', 'ex07'),
    ('Multi-bit bus with per-bit sync (incoherency)', 'ex09, ex10, ex24, ex37'),
    ('Reconvergence / divergence', 'ex12, ex13'),
    ('Pulse loss (fast->slow), pulse merge', 'ex15, ex17, ex37'),
    ('Handshake / qualified-data protocol violations', 'ex19, ex20, ex22'),
    ('Async FIFO bugs', 'ex24, ex25, ex26'),
    ('Reset synchronization / RDC', 'ex28, ex29, ex30, ex31, ex37'),
    ('Clock mux / clock gating', 'ex32, ex34'),
    ('Clean references (and justified constraints/waivers)', 'ex08, ex14, ex16, ex18, ex21, ex23, ex27, ex33, ex35'),
]
idx += ['| Category | Examples |', '|---|---|'] + [f'| {c} | {e} |' for c, e in cats]
idx += ['', '## Notes for trainers', '',
        '- Structural CDC can\'t see **protocol** bugs (pulse width, data stability, '
        'handshake closure). For ex15/17/19/20/37 the structural run is (partly) clean, and '
        'trainees should be pushed to `PROTO=1` and to reasoning about frequencies and traffic.',
        '- With `PROTO=1`, JG drives primary inputs freely, so even clean 2FF level '
        'synchronizers can fail `data_stable` unless the environment is constrained '
        '(e.g. `assume -env`). Ask trainees to tell environment counterexamples apart from design bugs.',
        '- Clean examples are not all "0 violations". ex33 needs written waivers. ex35 needs a '
        'static declaration. ex14/ex23 need Gray/FIFO declarations. That is intentional.',
        '- Line references in each answer key are generated from the RTL, so they stay correct '
        'if the RTL is regenerated with the same generator.', '']
open(f'{ROOT}/.doc/index.md', 'w').write('\n'.join(idx))

# ---- README.md (trainee facing, no spoilers) ---------------------------------
rd = ['# CDC bug-hunt - JasperGold CDC training examples', '',
      f'{len(metas)} small, synthesizable SystemVerilog designs with clock-domain and '
      'reset-domain crossings. **Some are correct and some contain one or more CDC/RDC '
      'bugs.** Your job is to find every bug with JasperGold CDC plus your own review, '
      'explain how it fails in silicon, and fix it.', '',
      '## Layout', '', '```',
      'RTL/CDC/',
      '├── README.md                 this file',
      '├── lib/                      shared synchronizer cells (cdc_sync_2ff, cdc_pulse_sync, cdc_reset_sync)',
      '├── exNN/',
      '│   ├── spec.md               what the block must do, its clocks and resets',
      '│   ├── rtl/*.sv              the design (top module = exNN_top)',
      '│   └── constraints.tcl       YOU write this (start from jg/constraints_template.tcl)',
      '├── flists/flist_NN.f         filelist for exNN (paths relative to RTL/CDC)',
      '└── jg/                       run_cdc.tcl, Makefile, constraints_template.tcl',
      '```', '',
      '## Running', '', '```bash',
      'cd RTL/CDC',
      'cp jg/constraints_template.tcl ex05/constraints.tcl   # then edit it from ex05/spec.md',
      'make -C jg EX=05             # batch: report in jg/out/ex05/violations.csv',
      'make -C jg EX=05 GUI=1       # same, then stay in the JasperGold GUI for debug',
      'make -C jg EX=05 PROTO=1     # also formally prove the CDC protocol checks',
      '```', '',
      'JasperGold must be on your `PATH` (`jg`). On this server it is '
      '`/man-vol1/tools/install/jasper_2019.12/bin`.', '',
      'Simulation compile check (Xcelium): '
      '`xrun -sv -elaborate -top ex05_top -f flists/flist_05.f`.', '',
      '## Rules of the game', '',
      '1. Read `spec.md` first. The spec defines what counts as "correct". Frequencies and '
      'traffic patterns matter.',
      '2. Write `constraints.tcl`: every clock and every reset. Assign primary inputs to their '
      'domains where the spec says so.',
      '3. Run JG CDC and classify **every** violation:',
      '   - **Bug**: give the failure scenario (what goes wrong in silicon, cycle by cycle) and a fix.',
      '   - **Constraint/waiver**: give the written justification. A waiver without evidence is a bug in review.',
      '4. A clean tool report does not mean a clean design. Some bugs are only visible to '
      'protocol checks (`PROTO=1`) or to a human who checks pulse widths, frequency ratios and data stability.',
      '5. Some designs are correct. Saying "no bugs" is a valid answer if you can defend it.',
      '6. Hand in a findings table per example:', '',
      '   | # | Signal / location | Category | Real bug? | Failure scenario | Fix |',
      '   |---|---|---|---|---|---|', '',
      '## Review checklist', '',
      '- Does every signal that crosses a domain go through an appropriate synchronizer?',
      '- Is the crossing launched from a **flop**, with no combinational logic in front?',
      '- Synchronizer: enough stages, same clock and same edge, no logic between stages, no fanout from stage 1?',
      '- Multi-bit: Gray code (and one step at a time), handshake, MUX-recirculation, or FIFO?',
      '- Signals synchronized separately and then combined (reconvergence)? One source synchronized twice?',
      '- Pulses: is the pulse wide enough for the destination? Are pulses spaced far enough apart?',
      '- Handshakes: is the data held stable until it has been captured? Is the handshake fully closed?',
      '- Resets: asserted asynchronously, released synchronously, **by the right clock**? Any combinational resets?',
      '- Reset-domain crossings: can a reset assertion in one block corrupt a block that keeps running?',
      '- Clocks: glitch-free muxing? Latch-based clock gating? Enables synchronized to the clock they gate?', '',
      '## Examples', '']
for lo, hi, g, name in GROUPS:
    rd += [f'### Group {g} - {name}', '', '| Example | Title | Filelist |', '|---|---|---|']
    for m in metas:
        if lo <= m['num'] <= hi:
            rd.append(f"| [{m['tag']}]({m['tag']}/spec.md) | {m['title']} | "
                      f"`flists/flist_{m['num']:02d}.f` |")
    rd.append('')
rd += ['Groups go roughly from easy to hard. ex37 is the capstone: it has several issues **and** several correct crossings.', '']
open(f'{ROOT}/README.md', 'w').write('\n'.join(rd))
print('finalized', len(metas))
