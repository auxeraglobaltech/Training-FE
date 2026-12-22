"""Small SVG helpers for the course page. Colours follow the page palette."""
PRI, ACC, BAD, MUTED, TEXT, BORDER, CODEBG = "#1a4fa0", "#0e7d6e", "#c62828", "#5c5c66", "#1c1c1e", "#e2e0db", "#f4f3ef"
GOOD_BG, BAD_BG, HINT_BG = "#e8f5e9", "#fdecea", "#fff8e1"

FILL = {"hdr": "#e8eef8", "sec": "#e0f2ef", "data": "#ffffff", "icv": "#fff8e1",
        "err": BAD_BG, "dim": CODEBG, "acc": "#d7efe9"}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def figure(svg, caption):
    return f'<figure class="fig">{svg}<figcaption>{caption}</figcaption></figure>'


def frame(fields, width=720, title=""):
    """fields: (label, size_text, weight, kind). A labelled byte-layout bar."""
    total = sum(f[2] for f in fields)
    x, h, y = 10, 44, 34
    usable = width - 20
    parts = [f'<svg viewBox="0 0 {width} 120" role="img" aria-label="{esc(title)}">']
    if title:
        parts.append(f'<text x="10" y="16" class="st">{esc(title)}</text>')
    for label, size, w, kind in fields:
        ww = usable * w / total
        stroke = BAD if kind == "err" else "#8a877f"
        parts.append(f'<rect x="{x:.1f}" y="{y}" width="{ww:.1f}" height="{h}" fill="{FILL[kind]}" stroke="{stroke}"/>')
        parts.append(f'<text x="{x+ww/2:.1f}" y="{y+27}" class="sl" text-anchor="middle">{esc(label)}</text>')
        parts.append(f'<text x="{x+ww/2:.1f}" y="{y+h+18}" class="ss" text-anchor="middle">{esc(size)}</text>')
        x += ww
    parts.append("</svg>")
    return "".join(parts)


def wave(signals, cycles, title="", width=720, notes=()):
    """signals: list of (name, kind, values). kind: clk | bit | bus | err.
    bit values: '0' / '1'.  bus values: label per cycle, '=' repeats previous.
    err: like bit but drawn in the error colour.  notes: (cycle, text) under the axis."""
    left, top, rowh = 110, 30, 34
    cw = (width - left - 10) / cycles
    height = top + rowh * len(signals) + 30 + (18 if notes else 0)
    p = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">']
    if title:
        p.append(f'<text x="10" y="16" class="st">{esc(title)}</text>')
    for c in range(cycles + 1):
        xx = left + c * cw
        p.append(f'<line x1="{xx:.1f}" y1="{top-4}" x2="{xx:.1f}" y2="{top+rowh*len(signals)}" stroke="{BORDER}" stroke-dasharray="2 3"/>')
    for r, (name, kind, vals) in enumerate(signals):
        y0 = top + r * rowh
        hi, lo = y0 + 6, y0 + 24
        p.append(f'<text x="8" y="{y0+20}" class="sl">{esc(name)}</text>')
        if kind == "clk":
            d = []
            for c in range(cycles):
                x0 = left + c * cw
                d.append(f"M{x0:.1f},{lo} L{x0:.1f},{hi} L{x0+cw/2:.1f},{hi} L{x0+cw/2:.1f},{lo} L{x0+cw:.1f},{lo}")
            p.append(f'<path d="{" ".join(d)}" stroke="{PRI}" fill="none" stroke-width="1.6"/>')
        elif kind in ("bit", "err"):
            col = BAD if kind == "err" else ACC
            prev = None
            for c in range(cycles):
                v = vals[c] if c < len(vals) else vals[-1]
                x0, x1 = left + c * cw, left + (c + 1) * cw
                yy = hi if v == "1" else lo
                if prev is not None and prev != v:
                    p.append(f'<line x1="{x0:.1f}" y1="{hi}" x2="{x0:.1f}" y2="{lo}" stroke="{col}" stroke-width="1.6"/>')
                p.append(f'<line x1="{x0:.1f}" y1="{yy}" x2="{x1:.1f}" y2="{yy}" stroke="{col if v == "1" else MUTED}" stroke-width="1.6"/>')
                prev = v
        else:
            c = 0
            while c < cycles:
                v = vals[c] if c < len(vals) else "="
                n = 1
                while c + n < cycles and (vals[c + n] if c + n < len(vals) else "=") == "=":
                    n += 1
                x0, x1 = left + c * cw + 2, left + (c + n) * cw - 2
                isbad = v.startswith("!")
                lab = v[1:] if isbad else v
                if lab:
                    stroke = BAD if isbad else "#8a877f"
                    fill = BAD_BG if isbad else "#ffffff"
                    p.append(f'<path d="M{x0:.1f},{(hi+lo)/2} L{x0+4:.1f},{hi} L{x1-4:.1f},{hi} L{x1:.1f},{(hi+lo)/2} L{x1-4:.1f},{lo} L{x0+4:.1f},{lo} Z" fill="{fill}" stroke="{stroke}"/>')
                    p.append(f'<text x="{(x0+x1)/2:.1f}" y="{(hi+lo)/2+4}" class="ss" text-anchor="middle">{esc(lab)}</text>')
                else:
                    p.append(f'<line x1="{x0:.1f}" y1="{(hi+lo)/2}" x2="{x1:.1f}" y2="{(hi+lo)/2}" stroke="{MUTED}"/>')
                c += n
    ya = top + rowh * len(signals) + 14
    for c in range(cycles):
        p.append(f'<text x="{left + c*cw + cw/2:.1f}" y="{ya}" class="ss" text-anchor="middle" fill="{MUTED}">{c}</text>')
    for c, t in notes:
        p.append(f'<text x="{left + c*cw + cw/2:.1f}" y="{ya+18}" class="ss" text-anchor="middle" fill="{BAD}">{esc(t)}</text>')
    p.append("</svg>")
    return "".join(p)


def box(x, y, w, h, label, sub="", kind="hdr"):
    stroke = BAD if kind == "err" else ("#0e7d6e" if kind == "acc" else "#8a877f")
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{FILL[kind]}" stroke="{stroke}"/>'
    s += f'<text x="{x+w/2}" y="{y+h/2+(0 if sub else 5)}" class="bl" text-anchor="middle">{esc(label)}</text>'
    if sub:
        s += f'<text x="{x+w/2}" y="{y+h/2+16}" class="ss" text-anchor="middle">{esc(sub)}</text>'
    return s


_mk = [0]


def arrow(x1, y1, x2, y2, label="", color="#5c5c66", lx=None, ly=None):
    s = f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.5" marker-end="url(#ah{_mk[0]})"/>'
    if label:
        tx = lx if lx is not None else (x1 + x2) / 2
        ty = ly if ly is not None else (y1 + y2) / 2 - 5
        s += f'<text x="{tx}" y="{ty}" class="ss" text-anchor="middle">{esc(label)}</text>'
    return s


def svg(w, h, body, label):
    mid = _mk[0]
    _mk[0] += 1                   # arrows of the NEXT figure use a new id
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">'
            f'<defs><marker id="ah{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="#5c5c66"/></marker></defs>{body}</svg>')
