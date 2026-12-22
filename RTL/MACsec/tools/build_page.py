#!/usr/bin/env python3
"""Build macsec-7-day-training.html.

Code excerpts are cut from the lab files and expected outputs from the Xcelium
logs in build/xcelium, so the page always matches what was actually run.
Run `make all` first, then `make page` (or python3 tools/build_page.py).
"""
import html, json, os, random, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from days_a import DAY1, DAY2, DAY3
from days_b import DAY4, DAY5
from days_c import DAY6, DAY7, BUG_INFO, MOCK, FIRST_WEEKS, INTERVIEW, GLOSSARY, COUNTERS

LOG = os.path.join(ROOT, "build", "xcelium")
OUT = os.path.join(ROOT, "macsec-7-day-training.html")
problems = []


def rd(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


def cut(fname, start, end, incl_end=True):
    """Lines of fname from the first line matching start to the next matching end."""
    lines = rd(fname).splitlines()
    for i, l in enumerate(lines):
        if re.search(start, l):
            for j in range(i, len(lines)):
                if j > i and re.search(end, lines[j]):
                    return "\n".join(lines[i:j + (1 if incl_end else 0)]), fname, i + 1
            break
    raise SystemExit(f"excerpt not found: {fname} {start}")


SNIPS = {
    "crc32": cut("macsec_pkg.sv", r"function automatic bit \[31:0\] crc32", r"endfunction"),
    "gf_mult": cut("macsec_pkg.sv", r"GCM bit order is", r"endfunction"),
    "lab2_core": cut("lab2_axis.sv", r"// Byte 0 of the frame goes to tdata", r"Receiver back-pressure", False),
    "rx_replay": cut("macsec_pkg.sv", r"// 4\. Replay check", r"endfunction"),
    "xpn_recover": cut("macsec_pkg.sv", r"function automatic bit \[63:0\] xpn_recover", r"endfunction"),
    "covergroup": cut("macsec_uvm_pkg.sv", r"// Sampled once per received frame", r"endgroup"),
}


def code_block(text, src="", lang="sv"):
    cap = f'<div class="src">{html.escape(src)}</div>' if src else ""
    return (f'<div class="codewrap">{cap}<button class="copy" type="button">Copy</button>'
            f'<pre class="code" data-lang="{lang}">{html.escape(text)}</pre></div>')


def snip(name):
    text, fname, line = SNIPS[name]
    return code_block(text, f"{fname}, from line {line}")


def sim_output(lab):
    """Program output from an Xcelium log: between 'xcelium> run' and 'Simulation complete'."""
    p = os.path.join(LOG, f"{lab}.log")
    if not os.path.exists(p):
        problems.append(f"missing log {p}")
        return "(run make all first)"
    lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    out, on = [], False
    for l in lines:
        if l.startswith("xcelium> run"):
            on = True
            continue
        if l.startswith("Simulation complete") or l.startswith("xcelium> exit"):
            on = False
        if on:
            out.append(l)
    while out and not out[0].strip():
        out.pop(0)
    return "\n".join(out).rstrip()


def lab7_output(bug=0):
    p = os.path.join(LOG, f"lab7_bug{bug}.log")
    if not os.path.exists(p):
        problems.append(f"missing log {p}")
        return "(run make all first)"
    keep = []
    for l in open(p, encoding="utf-8", errors="replace").read().splitlines():
        m = re.match(r"UVM_INFO \S+ @ \d+: \S+ \[(TEST|SB|COV)\] (.*)", l)
        if m:
            keep.append(f"[{m.group(1)}] {m.group(2)}")
        elif re.match(r"\s+R_[A-Z]+\s+\d+", l) or l.startswith("LAB7 RESULT"):
            keep.append(l)
    return "\n".join(keep)


def bug_symptoms(bug):
    p = os.path.join(LOG, f"lab7_bug{bug}.log")
    if not os.path.exists(p):
        problems.append(f"missing log {p}")
        return [], ""
    t = open(p, encoding="utf-8", errors="replace").read()
    res = re.search(r"LAB7 RESULT: .*", t)
    msgs = re.findall(r"UVM_ERROR \S+ @ \d+: \S+ \[SB\] (.*)", t)
    counts = {}
    for m in msgs:
        d = re.search(r"\((\d+) bytes, model (\d+)\), first difference at byte (\d+)", m)
        if d:
            n, e, i = (int(x) for x in d.groups())
            what = ("only the last byte differs" if n == e and i == n - 1 else
                    f"DUT and model lengths differ" if n != e else "data differs")
            m = m[:d.start()] + f"({what})"
        counts[m] = counts.get(m, 0) + 1
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:3]
    return top, res.group(0) if res else ""


def lab7_bug_table():
    rows = []
    for b in range(9):
        _, r = bug_symptoms(b)
        rows.append(f"BUG={b}  {r}")
    return "\n".join(rows)


def out_block(text, cmd):
    return (f'<div class="codewrap"><div class="src">Output from a real run: {html.escape(cmd)} (Xcelium 25.03)</div>'
            f'<button class="copy" type="button">Copy</button><pre class="out">{html.escape(text)}</pre></div>')


def fill(s):
    s = re.sub(r"\{\{CODE:(\w+)\}\}", lambda m: snip(m.group(1)), s)
    return s


# ----------------------------------------------------------------------------
# Day rendering
# ----------------------------------------------------------------------------
rng = random.Random(8021)          # fixed: the page is reproducible
qid = 0


def render_quiz(items):
    global qid
    out = ['<div class="quiz">']
    for q, opts, ans, why in items:
        qid += 1
        order = list(range(len(opts)))
        rng.shuffle(order)
        correct = order.index(ans)
        lens = [len(o) for o in opts]
        if max(lens) > 2.2 * min(lens) and min(lens) > 6:
            problems.append(f"quiz option lengths uneven: {q}")
        out.append(f'<div class="q" data-correct="{correct}"><p class="qq"><b>Q{qid}.</b> {html.escape(q)}</p>')
        for k, oi in enumerate(order):
            out.append(f'<button type="button" class="opt" data-i="{k}">{chr(65+k)}. {html.escape(opts[oi])}</button>')
        out.append(f'<p class="why" hidden>{html.escape(why)}</p></div>')
    out.append("</div>")
    return "".join(out)


def render_day(d, n):
    tt = sum(m for _, m in d["timetable"])
    if not 180 <= tt <= 240:
        problems.append(f"{d['id']} timetable adds up to {tt} min")
    h = [f'<section class="view" id="{d["id"]}" data-title="{html.escape(d["title"])}">',
         f'<h1>{html.escape(d["title"])}</h1>']
    h.append('<div class="grid2"><div class="card"><h2>Objectives</h2><ul>' +
             "".join(f"<li>{html.escape(o)}</li>" for o in d["objectives"]) + "</ul></div>")
    h.append('<div class="card"><h2>Today, ' + f'{tt // 60} h {tt % 60:02d} min</h2><table class="t tt">' +
             "".join(f"<tr><td>{html.escape(a)}</td><td>{m} min</td></tr>" for a, m in d["timetable"]) +
             f'<tr class="sum"><td>Total</td><td>{tt} min</td></tr></table></div></div>')
    h.append(f'<div class="know"><h2>You already know this</h2>{d["know"]}</div>')
    h.append('<h2>Concepts</h2>' + fill(d["concepts"]()))
    h.append('<h2>Lab</h2>' + fill(d["lab_intro"]))
    h.append(code_block(d["lab_run"], "Run from RTL/MACsec", "sh"))
    if d["lab_out"] == "lab7_bug0":
        h.append(out_block(lab7_output(0), "make lab7"))
    else:
        h.append(out_block(sim_output(d["lab_out"]), f"make {d['lab_run'].split()[1]}"))
    if d.get("lab_out2") == "gcm_xcheck":
        h.append(out_block(sim_output("gcm_xcheck"), "make xcheck"))
    if d.get("lab_out2") == "lab7_bugs":
        h.append(out_block(lab7_bug_table(), "make lab7_bugs"))
        h.append(render_bugs())
    h.append(d["lab_note"])
    h.append('<h3>Your turn</h3><ol>' + "".join(f"<li>{t}</li>" for t in d["turns"]) + "</ol>")
    a = d["activity"]
    ps = lambda t: "".join(f"<p>{html.escape(x)}</p>" for x in t.split("\n"))
    h.append(f'<div class="activity"><h2>Activity</h2>{ps(a["problem"])}'
             f'<button type="button" class="btn hintbtn">Show hint</button>'
             f'<div class="hint" hidden>{ps(a["hint"])}'
             f'<button type="button" class="btn solbtn">Show solution</button></div>'
             f'<div class="sol" hidden>{ps(a["solution"])}</div></div>')
    h.append("<h2>Quiz</h2>" + render_quiz(d["quiz"]))
    h.append("<h2>Good and bad practice</h2>")
    for g, b, why in d["practices"]:
        h.append(f'<div class="pair"><div class="good"><b>Good.</b> {html.escape(g)}</div>'
                 f'<div class="bad"><b>Bad.</b> {html.escape(b)}</div><p class="reason">{html.escape(why)}</p></div>')
    h.append('<h2>Ask the design team</h2><ol>' + "".join(f"<li>{html.escape(q)}</li>" for q in d["ask"]) + "</ol>")
    h.append('<h2>Reading</h2><table class="t"><tr><th>Source</th><th>What to read</th><th>Time</th></tr>' +
             "".join(f'<tr><td><a href="{html.escape(u)}" target="_blank" rel="noopener">{html.escape(t)}</a></td>'
                     f'<td>{html.escape(s)}</td><td>{str(m) + " min" if m else "-"}</td></tr>'
                     for t, u, s, m in d["reading"]) + "</table>")
    if d["id"] == "d7":
        h.append(render_mock())
    h.append("</section>")
    return "\n".join(h)


def render_bugs():
    h = ['<h3>The eight bugs: symptoms first</h3><p>Symptoms are taken from the real runs above (seed 1). '
         'Each reveal names the bug and the line that causes it.</p>']
    for b, name, where in BUG_INFO:
        top, res = bug_symptoms(b)
        sym = "".join(f"<li>{n} x {html.escape(m)}</li>" for m, n in top)
        h.append(f'<div class="bug"><p><b>BUG={b}</b>: {html.escape(res)}</p><ul>{sym}</ul>'
                 f'<button type="button" class="btn reveal">Reveal bug {b}</button>'
                 f'<div class="revealed" hidden><p><b>{html.escape(name)}.</b> {html.escape(where)}</p></div></div>')
    return "".join(h)


def render_mock():
    h = ['<h2>Mock review: 20 questions</h2><p>Answer out loud first, then open the model answer.</p>']
    for i, (q, a) in enumerate(MOCK, 1):
        h.append(f'<details class="qa"><summary>{i}. {html.escape(q)}</summary><p>{html.escape(a)}</p></details>')
    h.append('<h2>Your first two weeks on the project</h2><ul class="check">' +
             "".join(f'<li><label><input type="checkbox" data-k="fw{i}"> {html.escape(t)}</label></li>'
                     for i, t in enumerate(FIRST_WEEKS)) + "</ul>")
    return "".join(h)


DAYS = [DAY1, DAY2, DAY3, DAY4, DAY5, DAY6, DAY7]

# ----------------------------------------------------------------------------
# Start and reference views
# ----------------------------------------------------------------------------
START = f"""<section class="view" id="start" data-title="Start here">
<h1>MACsec in seven days</h1>
<p class="lead">A self-study course for a design verification engineer who knows SystemVerilog, UVM and AES, and has never worked with Ethernet. Three to four hours a day, with a lab every day.</p>
<h2>How it builds on your work</h2>
<table class="t"><tr><th>Already done</th><th>MACsec equivalent</th><th>Day</th></tr>
<tr><td>AES CTR mode</td><td>GCM encryption is CTR; only GHASH and the tag are new</td><td>3</td></tr>
<tr><td>SEQ_ID anti-replay</td><td>Packet number (PN) and replay window</td><td>5</td></tr>
<tr><td>CRC fail, reject, zero side effects</td><td>ICV fail, drop, PN state must not move</td><td>5</td></tr>
<tr><td>PING/PONG shadow context swap</td><td>SA rollover, AN 0 to 3</td><td>6</td></tr>
<tr><td>Key Manager sideload</td><td>SAK loading and protection</td><td>6</td></tr>
<tr><td>W1C/RO registers with RAL</td><td>SecY/SC/SA tables and counters</td><td>7</td></tr>
<tr><td>FIFO back-pressure</td><td>Up to 32 bytes added per frame, so TX must stall</td><td>2</td></tr></table>
<h2>Each day</h2>
<p>Objectives and a timetable, a link to what you already know, concepts with diagrams and real bytes, a lab with expected output, an activity, a quiz, good and bad practice, questions for the design team and reading.</p>
<p>The days build on each other. Day 5 (RX validation) matters most; do not skip it.</p>
<h2>Running the labs</h2>
{code_block('''cd RTL/MACsec
make lab1 ... lab7          # one lab, Xcelium (default)
make lab7 BUG=3             # lab 7 with planted bug 3
make lab7_bugs              # clean must PASS, bugs 1-8 must FAIL
make xcheck                 # GCM against Python cryptography (2048 vectors)
make all                    # everything
make all SIM=verilator      # labs 1-6 + xcheck in Verilator, lab 7 via pyslang''', "Makefile targets", "sh")}
<h2>What was run for this course</h2>
<ul>
<li>Labs 1 to 7 and the GCM cross-check pass in Xcelium 25.03. Labs 1 to 6 and the cross-check also pass in Verilator 5.38 (pip build).</li>
<li>Lab 2 was failing in Verilator because of a testbench race. Day 2 explains the root cause and the fix.</li>
<li>Lab 7: the clean DUT passes and each of the eight planted bugs fails, on seeds 1 to 5. UVM does not run in Verilator; there the lab 7 files are checked with pyslang (0 errors).</li>
<li>The RX decision explorer on Day 5 was compared with <code>macsec_rx_model</code> on all 864 input combinations: 0 differences.</li>
<li>Code blocks marked <em>illustrative, not compiled</em> were not compiled or run. Everything else on this page is cut from the lab files.</li>
</ul>
<h2>Conventions</h2>
<p>Byte order: element [0] of a byte array is the first byte on the wire. Hex is written most significant byte first unless a field is sent least significant first, like the FCS.</p>
<p>Where the standard, Linux and the model differ, the page says so. The published standard wins; check your IP's specification.</p>
<p>All reading links come from the course brief. No other links were added.</p>
</section>"""


def reference_view():
    links = []
    for d in DAYS:
        links.append(f'<h3>{html.escape(d["title"])}</h3><ul>' + "".join(
            f'<li><a href="{html.escape(u)}" target="_blank" rel="noopener">{html.escape(t)}</a>: {html.escape(s)}</li>'
            for t, u, s, m in d["reading"]) + "</ul>")
    return f"""<section class="view" id="ref" data-title="Reference">
<h1>Reference</h1>
<h2>SecTAG cheat sheet</h2>
<table class="t"><tr><th>Bytes</th><th>Field</th><th>Rule</th></tr>
<tr><td>0-1</td><td>EtherType 88E5</td><td>Otherwise not a MACsec frame</td></tr>
<tr><td>2</td><td>TCI/AN: V ES SC SCB E C AN[1:0]</td><td>V=0; SC=1 excludes ES and SCB; E=1 C=0 is for the KaY</td></tr>
<tr><td>3</td><td>SL</td><td>Secure data length if under 48, else 0; top two bits 0</td></tr>
<tr><td>4-7</td><td>PN</td><td>Big-endian; 0 is illegal without XPN</td></tr>
<tr><td>8-15</td><td>SCI (if SC=1)</td><td>MAC address and port</td></tr>
<tr><td>end-16</td><td>ICV</td><td>16 bytes after the secure data</td></tr></table>
<p>E/C: 11 encrypted, 00 integrity only, 10 KaY only. IV = SCI || PN (XPN: (SSCI || PN64) XOR salt). AAD = DA + SA + SecTAG + clear bytes.</p>
<h2>Counters</h2>
<table class="t"><tr><th>Counter</th><th>Model code</th><th>Meaning</th></tr>
{''.join(f"<tr><td>{html.escape(a)}</td><td><code>{html.escape(b)}</code></td><td>{html.escape(c)}</td></tr>" for a, b, c in COUNTERS)}
</table>
<h2>Tools</h2>
<ul><li><a href="#d2">Line-rate calculator</a> (Day 2)</li><li><a href="#d4">SecTAG decoder</a> (Day 4)</li>
<li><a href="#d5">RX decision explorer and replay window visualiser</a> (Day 5)</li></ul>
<h2>Glossary</h2>
<table class="t">{''.join(f"<tr><td><b>{html.escape(a)}</b></td><td>{html.escape(b)}</td></tr>" for a, b in GLOSSARY)}</table>
<h2>Interview questions</h2>
{''.join(f'<details class="qa"><summary>{i}. {html.escape(q)}</summary><p>{html.escape(a)}</p></details>' for i, (q, a) in enumerate(INTERVIEW, 1))}
<h2>All links by day</h2>
{''.join(links)}
</section>"""


# ----------------------------------------------------------------------------
# Page shell, CSS and JavaScript
# ----------------------------------------------------------------------------
CSS = r"""
:root{--bg:#f9f8f6;--surface:#ffffff;--border:#e2e0db;--primary:#1a4fa0;--accent:#0e7d6e;--codebg:#f4f3ef;
--text:#1c1c1e;--muted:#5c5c66;--good-bg:#e8f5e9;--good:#2e7d32;--bad-bg:#fdecea;--bad:#c62828;--hint:#fff8e1;}
*{box-sizing:border-box}
html{color-scheme:light}
body{margin:0;background:var(--bg);color:var(--text);font:17px/1.6 "Source Serif 4",Georgia,"Times New Roman",serif}
h1,h2,h3,h4,.side,.btn,button,header,.t th,figcaption,.src,.lbl{font-family:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",Arial,sans-serif}
h1{font-size:1.9rem;margin:.2rem 0 1rem;color:var(--primary)}
h2{font-size:1.35rem;margin:2rem 0 .6rem;border-bottom:1px solid var(--border);padding-bottom:.25rem}
h3{font-size:1.12rem;margin:1.5rem 0 .4rem}
code,pre,.code,.out{font-family:"JetBrains Mono",ui-monospace,Menlo,Consolas,monospace;font-size:.86rem}
code{background:var(--codebg);padding:.05em .3em;border-radius:3px}
a{color:var(--primary)}
header{position:fixed;top:0;left:0;right:0;height:52px;background:var(--surface);border-bottom:1px solid var(--border);
 display:flex;align-items:center;gap:12px;padding:0 16px;z-index:20}
header .brand{font-weight:600;color:var(--primary);white-space:nowrap}
.prog{flex:1;height:8px;background:var(--codebg);border-radius:4px;overflow:hidden;max-width:420px}
.prog span{display:block;height:100%;background:var(--accent);width:0}
.progtxt{color:var(--muted);font-size:.85rem;white-space:nowrap}
#burger{display:none;background:none;border:1px solid var(--border);border-radius:6px;padding:4px 10px;font-size:1.1rem;cursor:pointer}
.side{position:fixed;top:52px;bottom:0;left:0;width:240px;background:var(--surface);border-right:1px solid var(--border);
 overflow-y:auto;padding:12px 0;z-index:15}
.side a{display:flex;justify-content:space-between;padding:9px 18px;color:var(--text);text-decoration:none;font-size:.95rem}
.side a:hover{background:var(--codebg)}
.side a.on{background:#e8eef8;color:var(--primary);font-weight:600;border-left:3px solid var(--primary);padding-left:15px}
.side .tick{color:var(--accent);font-weight:700}
main{margin-left:240px;padding:72px 40px 60px;max-width:1100px}
.view{display:none}.view.on{display:block}
.lead{font-size:1.1rem;color:var(--muted)}
.card,.know,.activity,.tool,.pair,.bug{background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:14px 18px;margin:12px 0}
.know{border-left:4px solid var(--accent)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.grid2 .card h2{margin-top:0;font-size:1.1rem}
.t{border-collapse:collapse;width:100%;margin:10px 0;font-size:.93rem;background:var(--surface)}
.t th,.t td{border:1px solid var(--border);padding:6px 9px;text-align:left;vertical-align:top}
.t th{background:var(--codebg);font-weight:600}
.tt td:last-child{white-space:nowrap;text-align:right}.tt .sum td{font-weight:700}
.tablewrap{overflow-x:auto}
.codewrap{position:relative;margin:10px 0}
.src{font-size:.78rem;color:var(--muted);margin-bottom:3px;min-height:24px;padding-right:72px;line-height:24px}
pre.code,pre.out{background:var(--codebg);border:1px solid var(--border);border-radius:6px;padding:12px 14px;overflow-x:auto;margin:0;line-height:1.45}
pre.out{white-space:pre}
.copy{position:absolute;right:0;top:0;font-size:.75rem;padding:3px 8px;border:1px solid var(--border);background:var(--surface);border-radius:4px;cursor:pointer}
.k{color:#1a4fa0;font-weight:600}.c{color:#6a737d;font-style:italic}.s{color:#0e7d6e}.n{color:#9a4b00}
figure.fig{margin:14px 0;background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:10px}
figure.fig svg{width:100%;height:auto;display:block}
figcaption{font-size:.85rem;color:var(--muted);margin-top:6px}
svg .st{font:600 13px "IBM Plex Sans",Arial,sans-serif;fill:#1c1c1e}
svg .sl{font:12px "JetBrains Mono",monospace;fill:#1c1c1e}
svg .ss{font:11px "IBM Plex Sans",Arial,sans-serif;fill:#5c5c66}
svg .bl{font:600 12.5px "IBM Plex Sans",Arial,sans-serif;fill:#1c1c1e}
.btn{font-size:.9rem;padding:6px 14px;border:1px solid var(--primary);color:var(--primary);background:var(--surface);border-radius:6px;cursor:pointer;margin:4px 6px 4px 0}
.btn:hover{background:#e8eef8}
.hint{background:var(--hint);border-radius:6px;padding:8px 12px;margin-top:8px}
.sol{background:var(--good-bg);border-radius:6px;padding:8px 12px;margin-top:8px}
.quiz .q{background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:12px 16px;margin:10px 0}
.qq{margin:0 0 8px}
.opt{display:block;width:100%;text-align:left;margin:5px 0;padding:8px 12px;border:1px solid var(--border);background:var(--surface);border-radius:6px;cursor:pointer;font:inherit;font-size:.95rem}
.opt:hover{border-color:var(--primary)}
.opt.right{background:var(--good-bg);border-color:var(--good)}.opt.wrong{background:var(--bad-bg);border-color:var(--bad)}
.why{margin:8px 0 0;color:var(--muted)}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.pair .good{background:var(--good-bg);border-left:4px solid var(--good);padding:8px 10px;border-radius:4px}
.pair .bad{background:var(--bad-bg);border-left:4px solid var(--bad);padding:8px 10px;border-radius:4px}
.pair .reason{grid-column:1/3;margin:0;color:var(--muted);font-size:.93rem}
.lbl{display:inline-block;background:var(--hint);border:1px solid #e9d9a6;border-radius:4px;padding:2px 8px;font-size:.82rem}
details.qa{background:var(--surface);border:1px solid var(--border);border-radius:6px;padding:8px 12px;margin:6px 0}
details.qa summary{cursor:pointer;font-weight:600;font-family:"IBM Plex Sans",Arial,sans-serif}
ul.check{list-style:none;padding-left:0}ul.check li{margin:6px 0}
.navbtns{display:flex;justify-content:space-between;margin-top:40px;gap:10px}
.tool h3{margin-top:0}
.tool label{display:inline-block;margin:4px 14px 4px 0;font-family:"IBM Plex Sans",Arial,sans-serif;font-size:.9rem}
.tool input[type=number],.tool select{font:inherit;font-size:.9rem;padding:3px 6px;border:1px solid var(--border);border-radius:4px;max-width:140px}
.tool textarea{width:100%;font-family:"JetBrains Mono",monospace;font-size:.8rem;border:1px solid var(--border);border-radius:4px;padding:6px}
.res{background:var(--codebg);border-radius:6px;padding:8px 12px;margin-top:8px;font-size:.93rem;overflow-x:auto}
.res .okc{color:var(--good);font-weight:700}.res .bdc{color:var(--bad);font-weight:700}
.pnline{display:flex;flex-wrap:wrap;gap:3px;margin-top:8px}
.pnline span{min-width:36px;text-align:center;font:12px "JetBrains Mono",monospace;padding:4px 2px;border:1px solid var(--border);border-radius:3px;background:var(--surface)}
.pnline .late{background:var(--bad-bg)}.pnline .win{background:#e0f2ef}.pnline .nx{outline:2px solid var(--primary)}
@media (max-width:800px){
 #burger{display:block}.side{transform:translateX(-100%);transition:transform .2s}.side.open{transform:none;box-shadow:0 0 20px rgba(0,0,0,.15)}
 main{margin-left:0;padding:68px 16px 40px}.grid2,.pair{grid-template-columns:1fr}.pair .reason{grid-column:1}
 .prog{max-width:none}.brand{font-size:.9rem}.progtxt{display:none}
 .t{display:block;overflow-x:auto}
 h1{font-size:1.5rem}
}
"""

JS_MAIN = r"""
(function(){
var views=[].slice.call(document.querySelectorAll('.view'));
var ids=views.map(function(v){return v.id;});
var DAYS=['d1','d2','d3','d4','d5','d6','d7'];
function load(k,d){try{var v=localStorage.getItem(k);return v===null?d:JSON.parse(v);}catch(e){return d;}}
function save(k,v){try{localStorage.setItem(k,JSON.stringify(v));}catch(e){}}
var visited=load('macsec7.visited',{});
var side=document.getElementById('side');
function render(){
  var n=DAYS.filter(function(d){return visited[d];}).length;
  document.getElementById('progbar').style.width=(100*n/7)+'%';
  document.getElementById('progtxt').textContent=n+' of 7 days visited';
  [].forEach.call(side.querySelectorAll('a'),function(a){
    var t=a.querySelector('.tick'); if(t) t.textContent=visited[a.dataset.v]?'✓':'';});
}
function show(id){
  if(ids.indexOf(id)<0) id='start';
  views.forEach(function(v){v.classList.toggle('on',v.id===id);});
  [].forEach.call(side.querySelectorAll('a'),function(a){a.classList.toggle('on',a.dataset.v===id);});
  if(DAYS.indexOf(id)>=0){visited[id]=true;save('macsec7.visited',visited);}
  render(); side.classList.remove('open'); window.scrollTo(0,0);
}
window.addEventListener('hashchange',function(){show(location.hash.slice(1));});
document.getElementById('burger').addEventListener('click',function(){side.classList.toggle('open');});
views.forEach(function(v,i){
  var nb=document.createElement('div'); nb.className='navbtns';
  var p=i>0?'<a class="btn" href="#'+ids[i-1]+'">&larr; '+views[i-1].dataset.title+'</a>':'<span></span>';
  var n=i<views.length-1?'<a class="btn" href="#'+ids[i+1]+'">'+views[i+1].dataset.title+' &rarr;</a>':'<span></span>';
  nb.innerHTML=p+n; v.appendChild(nb);
});
// quizzes
[].forEach.call(document.querySelectorAll('.q'),function(q){
  var c=+q.dataset.correct;
  [].forEach.call(q.querySelectorAll('.opt'),function(b){
    b.addEventListener('click',function(){
      [].forEach.call(q.querySelectorAll('.opt'),function(x){x.classList.remove('right','wrong');});
      var i=+b.dataset.i; b.classList.add(i===c?'right':'wrong');
      if(i!==c) q.querySelectorAll('.opt')[c].classList.add('right');
      var w=q.querySelector('.why'); w.hidden=false;
      w.textContent=(i===c?'Correct. ':'Not quite. ')+w.textContent.replace(/^(Correct\. |Not quite\. )/,'');
    });});
});
// hint then solution
[].forEach.call(document.querySelectorAll('.activity'),function(a){
  var h=a.querySelector('.hint'),s=a.querySelector('.sol');
  a.querySelector('.hintbtn').addEventListener('click',function(){h.hidden=false;this.hidden=true;});
  a.querySelector('.solbtn').addEventListener('click',function(){s.hidden=false;this.hidden=true;});
});
[].forEach.call(document.querySelectorAll('.reveal'),function(b){
  b.addEventListener('click',function(){b.nextElementSibling.hidden=false;b.hidden=true;});});
// checklist
[].forEach.call(document.querySelectorAll('ul.check input'),function(c){
  var st=load('macsec7.check',{}); c.checked=!!st[c.dataset.k];
  c.addEventListener('change',function(){var s=load('macsec7.check',{});s[c.dataset.k]=c.checked;save('macsec7.check',s);});
});
// highlighting and copy
var KWS='module|endmodule|function|endfunction|task|endtask|class|endclass|begin|end|if|else|for|foreach|repeat|while|do|return|automatic|logic|bit|int|byte|string|always|initial|assign|input|output|interface|endinterface|clocking|endclocking|default|assert|property|covergroup|endgroup|coverpoint|cross|bins|iff|static|new|typedef|enum|struct|packed|localparam|import|package|endpackage|void|case|endcase';
var TOK=new RegExp("(\\b\\d+'[hdbo][0-9a-fA-F_xz]+\\b|\\b\\d+\\b)|\\b("+KWS+")\\b",'g');
function hl(t){
  var esc=t.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  var parts=esc.split(/(\/\/[^\n]*|"(?:[^"\\\n]|\\.)*")/);
  return parts.map(function(p,i){
    if(i%2===1) return p.indexOf('//')===0?'<span class="c">'+p+'</span>':'<span class="s">'+p+'</span>';
    // one pass, so a keyword is never matched inside markup added for a number
    return p.replace(TOK,function(m,num,kw){return num?'<span class="n">'+num+'</span>':'<span class="k">'+kw+'</span>';});
  }).join('');
}
[].forEach.call(document.querySelectorAll('pre.code[data-lang=sv]'),function(p){p.innerHTML=hl(p.textContent);});
[].forEach.call(document.querySelectorAll('.copy'),function(b){
  b.addEventListener('click',function(){
    var t=b.parentNode.querySelector('pre').textContent;
    function done(){b.textContent='Copied';setTimeout(function(){b.textContent='Copy';},1200);}
    if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(done,function(){fallback();});}else fallback();
    function fallback(){var a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();
      try{document.execCommand('copy');done();}catch(e){}document.body.removeChild(a);}
  });});
show(location.hash.slice(1)||'start');
})();
"""

JS_TOOLS = r"""
(function(){
function el(id){return document.getElementById(id);}
function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;');}
// 1. Line-rate calculator
var lr=el('tool-linerate');
if(lr){
  lr.innerHTML='<h3>Line-rate calculator</h3><label>Speed (Gb/s) <input type="number" id="lr-g" value="100" min="0.01" step="any"></label>'+
   '<label>Frame size, DA to FCS (bytes) <input type="number" id="lr-f" value="64" min="1"></label>'+
   '<label>Overhead (bytes) <input type="number" id="lr-o" value="32" min="0"></label><div class="res" id="lr-r"></div>'+
   '<p class="src">Each frame also costs 8 bytes of preamble/SFD and 12 bytes of gap.</p>';
  function calc(){
    var g=+el('lr-g').value,f=+el('lr-f').value,o=+el('lr-o').value;
    if(!(g>0&&f>0&&o>=0)){el('lr-r').textContent='Enter positive numbers.';return;}
    var a=g*1e9/((f+20)*8)/1e6,b=g*1e9/((f+o+20)*8)/1e6;
    el('lr-r').innerHTML='Plain: <b>'+a.toFixed(2)+' Mfps</b> &nbsp; With overhead: <b>'+b.toFixed(2)+
      ' Mfps</b> &nbsp; Lost: <b>'+(100*(1-b/a)).toFixed(1)+'%</b> of the frame rate';
  }
  ['lr-g','lr-f','lr-o'].forEach(function(i){el(i).addEventListener('input',calc);}); calc();
}
// 2. SecTAG decoder
var sd=el('tool-sectag');
var SAMPLE='D609B1F056637A0D46DF998D 88E5 2E 00 B2C28465 12153524C0895E81 701AFA1CC039C0D765128A665DAB69243899BF7318CCDC81C9931DA17FBE8EDD7D17CB8B4C26FC81E3284F2B7FBA713D 4F8D55E7D3F06FD5A13C0C29B9D5B880';
if(sd){
  sd.innerHTML='<h3>SecTAG decoder</h3><p class="src">Paste a frame in hex from DA onwards, without FCS. Spaces are ignored.</p>'+
   '<textarea id="sd-in" rows="4">'+SAMPLE+'</textarea><div><button type="button" class="btn" id="sd-go">Decode</button>'+
   '<button type="button" class="btn" id="sd-ex">IEEE 60-byte example</button></div><div class="res" id="sd-r"></div>';
  function hx(b,s,n){return b.slice(s,s+n).map(function(x){return ('0'+x.toString(16).toUpperCase()).slice(-2);}).join('');}
  function dec(){
    var t=el('sd-in').value.replace(/[^0-9a-fA-F]/g,''), r=el('sd-r'), out=[], bad=[], note=[];
    if(t.length%2){r.innerHTML='<span class="bdc">Odd number of hex digits.</span>';return;}
    var b=[];for(var i=0;i<t.length;i+=2)b.push(parseInt(t.substr(i,2),16));
    if(b.length<14){r.innerHTML='<span class="bdc">Too short: need at least DA, SA and EtherType (14 bytes).</span>';return;}
    out.push('DA '+hx(b,0,6)+'  SA '+hx(b,6,6)+'  EtherType '+hx(b,12,2));
    if(b[12]!==0x88||b[13]!==0xE5){out.push('Not a MACsec frame: strict mode counts InPktsNoTag, otherwise InPktsUntagged.');r.innerHTML=esc(out.join('\n')).replace(/\n/g,'<br>');return;}
    if(b.length<12+8+1+16){bad.push('Shorter than DA+SA+8-byte SecTAG+1+ICV: bad tag');}
    if(b.length>=16){
      var c=b[14],v=c>>7&1,es=c>>6&1,sc=c>>5&1,scb=c>>4&1,e=c>>3&1,cc=c>>2&1,an=c&3,sl=b[15],tl=sc?16:8;
      out.push('TCI/AN '+hx(b,14,1)+': V='+v+' ES='+es+' SC='+sc+' SCB='+scb+' E='+e+' C='+cc+' AN='+an);
      out.push('SL '+sl+(sl?' (short frame)':' (48 bytes or more)')+'   PN '+(b.length>=20?hx(b,16,4)+' = '+(((b[16]<<24)>>>0)+(b[17]<<16)+(b[18]<<8)+b[19]):'?'));
      if(sc) out.push('SCI '+hx(b,20,8)); else if(es) out.push('SCI not sent: source MAC + port 0001'); else if(scb) out.push('SCI not sent: source MAC + port 0000'); else out.push('SCI not sent: the receiver uses its single SC');
      out.push('Mode: '+(e&&cc?'encrypted':(!e&&!cc?'integrity only':(e&&!cc?'E=1 C=0, reserved for the KaY':'E=0 C=1, not produced by the default cipher suite'))));
      if(e&&!cc) bad.push('E=1, C=0: KaY frame, not delivered to the controlled port');
      if(v) bad.push('V=1: bad tag');
      if(sc&&(es||scb)) bad.push('SC=1 together with ES or SCB: bad tag');
      if(sl>63) bad.push('SL top two bits set: bad tag');
      else if(sl>=48) note.push('SL '+sl+' is 48 or more: Linux rejects it; macsec_rx_model accepts it if the length matches. Check your IP spec.');
      if(b.length>=20&&b[16]===0&&b[17]===0&&b[18]===0&&b[19]===0) bad.push('PN = 0: bad tag (non-XPN)');
      var slen;
      if(sl){ slen=sl; var need=12+tl+sl+16;
        if(b.length<need) bad.push('SL says '+sl+' bytes but the frame is too short: bad tag');
        else if(b.length>need){ if(b.length>60) bad.push('Extra bytes after the ICV and frame longer than 60: bad tag');
          else note.push((b.length-need)+' padding byte(s) after the ICV: the model accepts this up to 60 bytes; Linux drops it as a bad tag.');}}
      else { slen=b.length-12-tl-16; if(slen<48) bad.push('SL=0 but the secure data is only '+slen+' bytes: bad tag'); }
      if(slen>=0&&b.length>=12+tl+slen+16){
        out.push('Secure data '+slen+' bytes, ICV '+hx(b,12+tl+slen,16));
        out.push('AAD (if C=1, offset 0): DA+SA+SecTAG = '+(12+tl)+' bytes;  IV = '+(sc?hx(b,20,8):'(SCI)')+' || '+hx(b,16,4));
      }
    }
    var h=esc(out.join('\n')).replace(/\n/g,'<br>');
    h+= bad.length? '<br><span class="bdc">Rules broken:</span><br>'+bad.map(esc).join('<br>') : '<br><span class="okc">No SecTAG rule broken.</span>';
    if(note.length) h+='<br><b>Notes:</b><br>'+note.map(esc).join('<br>');
    r.innerHTML=h;
  }
  el('sd-go').addEventListener('click',dec);
  el('sd-ex').addEventListener('click',function(){el('sd-in').value=SAMPLE;dec();});
  dec();
}
// 3. RX decision explorer (logic in rxDecide, checked against macsec_rx_model)
var rx=el('tool-rxexplorer');
if(rx){
  function sel(id,lab,opts){return '<label>'+lab+' <select id="'+id+'">'+opts.map(function(o){return '<option value="'+o[0]+'">'+o[1]+'</option>';}).join('')+'</select></label>';}
  rx.innerHTML='<h3>RX decision explorer</h3><p class="src">Agrees with macsec_rx_model on all 864 combinations (checked with tools/check_rx_explorer.js).</p>'+
    sel('rx-vf','Validate mode',[['strict','strict'],['check','check'],['disabled','disabled']])+
    sel('rx-tg','EtherType',[['1','88E5 (MACsec)'],['0','other']])+
    sel('rx-ec','E, C',[['11','E=1 C=1 encrypted'],['00','E=0 C=0 integrity only'],['10','E=1 C=0']])+
    sel('rx-br','SecTAG',[['0','well formed'],['1','breaks a rule']])+
    sel('rx-sa','SC and SA',[['1','present, in use'],['0','missing']])+
    sel('rx-pn','PN position',[['new','at or above next PN'],['window','in window (dup or reorder)'],['old','below lowest PN']])+
    sel('rx-rp','Replay protect',[['1','on'],['0','off']])+
    sel('rx-icv','ICV',[['good','good'],['bad','bad']])+'<div class="res" id="rx-r"></div>';
  function go(){
    var o={vf:el('rx-vf').value,tagged:el('rx-tg').value==='1',broken:el('rx-br').value==='1',ec:el('rx-ec').value,
           sa:el('rx-sa').value==='1',pn:el('rx-pn').value,rp:el('rx-rp').value==='1',icv:el('rx-icv').value};
    var r=rxDecide(o);
    el('rx-r').innerHTML='<ol>'+r.path.map(function(p){return '<li>'+esc(p)+'</li>';}).join('')+'</ol>'+
      'Counter: <b>'+esc(r.counter)+'</b> ('+r.code+') &nbsp; '+(r.deliver?'<span class="okc">deliver</span>':'<span class="bdc">drop</span>');
  }
  [].forEach.call(rx.querySelectorAll('select'),function(s){s.addEventListener('change',go);}); go();
}
// 4. Replay window visualiser (ICV assumed good)
var rp=el('tool-replay');
if(rp){
  rp.innerHTML='<h3>Replay window visualiser</h3><p class="src">Every frame is assumed to pass the ICV. Rules as in macsec_rx_model.</p>'+
    '<label>Window <input type="number" id="rp-w" value="2" min="0"></label><label><input type="checkbox" id="rp-on" checked> replay protect</label>'+
    '<label>PN <input type="number" id="rp-pn" value="6" min="0"></label><button type="button" class="btn" id="rp-send">Send</button>'+
    '<button type="button" class="btn" id="rp-reset">Reset</button><button type="button" class="btn" id="rp-demo">Lab 5 example: 6, 5, 4, 5</button>'+
    '<div class="res" id="rp-st"></div><div class="pnline" id="rp-line"></div><div class="res" id="rp-log"></div>';
  var st={next:1,low:1,log:[]};
  function draw(){
    el('rp-st').innerHTML='next PN <b>'+st.next+'</b> &nbsp; lowest acceptable PN <b>'+st.low+'</b>';
    var a=Math.max(1,st.low-4),z=st.next+4,h='';
    for(var p=a;p<=z;p++) h+='<span class="'+(p<st.low?'late':(p<st.next?'win':''))+(p===st.next?' nx':'')+'">'+p+'</span>';
    el('rp-line').innerHTML=h;
    el('rp-log').innerHTML=st.log.length?st.log.map(esc).join('<br>'):'Send PNs in any order.';
  }
  function send(pn){
    var w=Math.max(0,+el('rp-w').value||0),on=el('rp-on').checked,r;
    if(!(pn>=0)){return;}
    if(pn===0){r='BadTag (PN 0 is illegal)';}
    else{ var late=pn<st.low;
      if(late&&on) r='Late, dropped';
      else{ if(pn>=st.next) st.next=pn+1;
        if(st.next>w&&st.next-w>st.low) st.low=st.next-w;
        r=late?'Delayed, delivered':'OK'; } }
    st.log.unshift('PN '+pn+': '+r+'   (next '+st.next+', lowest '+st.low+')'); draw();
  }
  el('rp-send').addEventListener('click',function(){send(Math.floor(+el('rp-pn').value));});
  el('rp-reset').addEventListener('click',function(){st={next:1,low:1,log:[]};draw();});
  el('rp-demo').addEventListener('click',function(){st={next:1,low:1,log:[]};el('rp-w').value=2;el('rp-on').checked=true;[6,5,4,5].forEach(send);});
  draw();
}
})();
"""


def build():
    side = ['<nav class="side" id="side">', '<a href="#start" data-v="start">Start here</a>']
    for i, d in enumerate(DAYS, 1):
        short = d["title"].split(". ", 1)[1]
        side.append(f'<a href="#{d["id"]}" data-v="{d["id"]}"><span>Day {i}. {html.escape(short)}</span><span class="tick"></span></a>')
    side.append('<a href="#ref" data-v="ref">Reference</a></nav>')
    body = [START] + [render_day(d, i) for i, d in enumerate(DAYS, 1)] + [reference_view()]
    rxjs = open(os.path.join(HERE, "rx_explorer.js"), encoding="utf-8").read()
    rxjs = rxjs.replace("if (typeof module !== 'undefined') module.exports = { rxDecide: rxDecide, RX_COUNTER: RX_COUNTER };", "")
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MACsec in Seven Days</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600&family=JetBrains+Mono:wght@400;600&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&display=swap" rel="stylesheet">
<style>{CSS}</style></head>
<body>
<header><button id="burger" type="button" aria-label="Menu">&#9776;</button><span class="brand">MACsec in seven days</span>
<div class="prog" aria-label="progress"><span id="progbar"></span></div><span class="progtxt" id="progtxt"></span></header>
{''.join(side)}
<main>
{''.join(body)}
</main>
<script>{rxjs}</script>
<script>{JS_MAIN}</script>
<script>{JS_TOOLS}</script>
</body></html>
"""
    # Wrap wide tables so they scroll instead of overflowing on phones
    page = page.replace('<table class="t', '<div class="tablewrap"><table class="t').replace('</table>', '</table></div>')
    # Paragraph length rule: at most 3 sentences
    for p in re.findall(r"<p>(.*?)</p>", page, flags=re.S):
        txt = re.sub(r"<[^>]+>", "", p)
        n = len(re.findall(r"[.!?](?:\s|$)", re.sub(r"\b(e\.g|i\.e|vs|etc)\.", "x", txt)))
        if n > 3:
            problems.append(f"paragraph with {n} sentences: {txt[:70]}...")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"wrote {OUT} ({len(page)//1024} KB)")
    for p in problems:
        print("WARN", p)


if __name__ == "__main__":
    build()
