"""Shared helpers for generating RTL/CDC training examples."""
import json, os, re, textwrap

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
META = os.path.join(os.path.dirname(__file__), 'meta')

LIB = {
    'sync':  'lib/cdc_sync_2ff.sv',
    'pulse': 'lib/cdc_pulse_sync.sv',
    'rst':   'lib/cdc_reset_sync.sv',
}


def _w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        f.write(text)


def _d(s):
    return textwrap.dedent(s).strip('\n') + '\n'


def ex(num, title, files, spec, doc, clocks, resets, lib=(), clean=False,
       issues=(), constraints_extra=''):
    """
    num        : int
    title      : neutral title shown to trainees
    files      : list of (filename, sv_text); last one must hold module exNN_top
    spec       : markdown body describing function (no hints)
    doc        : markdown answer key; {{L:file.sv:regex}} -> exNN/rtl/file.sv:LINE
    clocks     : list of (name, freq, note)
    resets     : list of (name, active, domain, note)
    lib        : keys into LIB
    issues     : short issue labels for the index matrix
    """
    tag = f'ex{num:02d}'
    top = f'{tag}_top'
    rtl_paths = []
    texts = {}
    for fname, body in files:
        body = _d(body)
        rel = f'{tag}/rtl/{fname}'
        hdr = (f'// {"=" * 74}\n'
               f'//  {rel}\n'
               f'//  CDC training example {num:02d} - {title}\n'
               f'// {"=" * 74}\n')
        body = hdr + body
        _w(os.path.join(ROOT, rel), body)
        rtl_paths.append(rel)
        texts[fname] = body

    # ---- filelist -------------------------------------------------------
    fl = [f'// flist_{num:02d}.f  -  {tag}: {title}',
          f'// Paths are relative to RTL/CDC.  Top module: {top}', '']
    if lib:
        fl.append('// ---- shared CDC library cells ----')
        fl += [LIB[k] for k in lib]
        fl.append('')
    fl.append('// ---- example RTL (leaf first, top last) ----')
    fl += rtl_paths
    _w(os.path.join(ROOT, 'flists', f'flist_{num:02d}.f'), '\n'.join(fl) + '\n')

    # ---- spec.md (trainee facing) --------------------------------------
    s = [f'# {tag} - {title}', '', _d(spec), '## Clocks', '',
         '| Clock | Nominal frequency | Notes |', '|---|---|---|']
    s += [f'| `{c}` | {f} | {n} |' for c, f, n in clocks]
    s += ['', '## Resets', '', '| Reset | Active | Domain | Notes |', '|---|---|---|---|']
    s += [f'| `{r}` | {a} | {d} | {n} |' for r, a, d, n in resets]
    s += ['', 'A reset listed with a clock as its domain is already synchronized to that '
          'clock (async assert, sync de-assert) **outside** this block. A reset listed '
          'as `async` is a raw asynchronous reset.']
    s += ['', '## Build', '',
          f'- Filelist: `flists/flist_{num:02d}.f`',
          f'- Top: `{top}`',
          f'- Run: `make -C jg EX={num:02d}` (see top-level README)', '',
          '## Your task', '',
          '1. Write `constraints.tcl` in this folder (clocks + resets from the tables above).',
          '2. Run JasperGold CDC and go through **every** violation.',
          '3. For each one decide: real bug, or needs a constraint/waiver? Justify it.',
          '4. For each real bug, write the failure scenario and a fix.',
          '5. Some examples are clean. "No real bugs" is a valid answer if you can defend it.', '']
    _w(os.path.join(ROOT, tag, 'spec.md'), '\n'.join(s))

    # ---- answer-key constraints ----------------------------------------
    c = [f'# Reference constraints for {tag} (answer key)']
    c += [f'clock {cn}' for cn, _, _ in clocks]
    rexp = []
    for rn, act, _, _ in resets:
        rexp.append(f'!{rn}' if act.lower().startswith('low') else rn)
    if rexp:
        c.append('reset -expression {' + ' '.join(rexp) + '}')
    clk_names = {cn for cn, _, _ in clocks}
    for rn, _, dom, _ in resets:
        if dom in clk_names:   # reset already synchronized to this clock upstream
            c.append(f'check_cdc -clock_domain -port {{{rn}}} -clock_signal {dom}')
    if constraints_extra:
        c.append(_d(constraints_extra).rstrip())
    _w(os.path.join(ROOT, '.doc', 'constraints', f'{tag}.tcl'), '\n'.join(c) + '\n')

    # ---- answer key ----------------------------------------------------
    def repl(m):
        fname, rx = m.group(1), m.group(2)
        for i, line in enumerate(texts[fname].splitlines(), 1):
            if re.search(rx, line):
                return f'`{tag}/rtl/{fname}:{i}`'
        raise ValueError(f'{tag}: pattern {rx!r} not found in {fname}')
    doc = re.sub(r'\{\{L:([^:}]+):(.+?)\}\}', repl, _d(doc))
    verdict = 'CLEAN' if clean else f'BUGGY ({len(issues)} issue{"s" if len(issues) != 1 else ""})'
    head = [f'# {tag} - {title} - ANSWER KEY', '',
            f'**Verdict:** {verdict}', '',
            f'**Files:** ' + ', '.join(f'`{p}`' for p in rtl_paths), '',
            f'**Reference constraints:** `.doc/constraints/{tag}.tcl`', '']
    _w(os.path.join(ROOT, '.doc', f'{tag}.md'), '\n'.join(head) + doc +
       '\n<!-- JG-RESULTS -->\n')

    os.makedirs(META, exist_ok=True)
    with open(os.path.join(META, f'{tag}.json'), 'w') as f:
        json.dump({'num': num, 'tag': tag, 'title': title, 'clean': clean,
                   'issues': list(issues), 'top': top}, f)
