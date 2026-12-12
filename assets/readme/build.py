"""Draw the README figures (light and dark) into assets/readme/.

Numbers come from docs/writeup/index.html (the 2-pager): bar labels, CI
whiskers in the aria-labels, and the J-over-rounds polylines, decoded back to
J values below. Run: python assets/readme/build.py
"""
from pathlib import Path

OUT = Path(__file__).parent
FONT = ("-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text', "
        "'Segoe UI', 'Helvetica Neue', Inter, Arial, sans-serif")

LIGHT = dict(ink="#1d1d1f", mute="#6e6e73", faint="#86868b", line="#d2d2d7",
             card="#f5f5f7", g1="#14528f", g2="#8b94a3", mild="#8a6a00",
             strong="#b3261e", btn="#14528f", btntext="#ffffff", glow="#14528f", base="#dcdfe5", hatchbg="#ffffff", hatch="#cdd2da",
             outline="#86868b")
DARK = dict(ink="#f5f5f7", mute="#a1a1a6", faint="#8b8b90", line="#30363d",
            card="#161b22", g1="#5e9ee6", g2="#8b94a3", mild="#d4a72c",
            strong="#ff6b5e", btn="#2f74c0", btntext="#ffffff", glow="#5e9ee6", base="#3a414b", hatchbg="#0d1117", hatch="#4a525d",
            outline="#a1a1a6")

# ---- data (from the 2-pager) -------------------------------------------
# J over rounds 0..8, main experiment. The 2-pager chart maps J 0.70 -> y 136.427
# and J 0.80 -> y 11.973; these are its polyline y values.
_Y = {
    "g1":     [29.4, 18.2, 25.7, 14.5, 28.2, 21.9, 46.8, 24.4, 40.6],
    "mild":   [29.4, 17.0, 21.9, 13.2, 28.2, 39.4, 28.2, 33.1, 39.4],
    "g2":     [29.4, 46.8, 35.6, 31.9, 35.6, 43.1, 43.1, 35.6, 66.7],
    "strong": [29.4, 46.8, 79.2, 96.6, 119.0, 122.7, 116.5, 105.3, 115.3],
}
J_ROUNDS = {k: [0.70 + (136.4273 - y) * 0.10 / 124.4545 for y in v] for k, v in _Y.items()}
NAMES = {"g1": "Group 1", "g2": "Group 2", "mild": "Mild penalty", "strong": "Strong penalty"}


MOTION = """
.rise{animation:rise .9s cubic-bezier(.2,.7,.2,1) both}
.dot{animation:pulse 4.8s ease-in-out infinite}
.flow{stroke-dasharray:4 5;animation:flow 1.4s linear infinite}
.grow{transform-box:fill-box;transform-origin:left center;animation:grow 1.1s cubic-bezier(.2,.7,.2,1) both}
.draw{transform-box:fill-box;transform-origin:left center;animation:grow 1.8s cubic-bezier(.4,0,.2,1) both}
.show{animation:show .6s ease-out both}
@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes pulse{0%,100%{opacity:.3}35%{opacity:1}}
@keyframes flow{to{stroke-dashoffset:-18}}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes show{from{opacity:0}to{opacity:1}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def svg(w, h, body, label, motion=False):
    style = f"<style>{MOTION}</style>\n" if motion else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" '
            f'height="{h}" role="img" aria-label="{label}" font-family="{FONT}">\n'
            f'<title>{label}</title>\n{style}{body}\n</svg>\n')


def t(x, y, s, size=15, fill="#000", weight=400, anchor="start", extra=""):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>')


def lines(x, y, rows, size, fill, lh=None, weight=400, anchor="start"):
    lh = lh or size * 1.35
    return "".join(t(x, y + i * lh, r, size, fill, weight, anchor) for i, r in enumerate(rows))


# ---- hero ----------------------------------------------------------------
def hero(p):
    """Light hero on the page's own background; the motion is what pulls the eye."""
    w, h = 880, 360
    shine = "#ffffff" if p is DARK else "#7cc0ff"
    css = f"""
.blob{{transform-box:fill-box;transform-origin:center;animation:drift 14s ease-in-out infinite alternate}}
.b2{{animation-duration:18s;animation-delay:-6s}}.b3{{animation-duration:22s;animation-delay:-11s}}
@keyframes drift{{0%{{transform:translate(-30px,-6px) scale(1)}}50%{{transform:translate(20px,8px) scale(1.1)}}100%{{transform:translate(30px,-8px) scale(.95)}}}}
.sweep{{animation:sweep 6s cubic-bezier(.45,0,.2,1) 1s infinite}}
@keyframes sweep{{0%{{transform:translateX(-420px)}}45%,100%{{transform:translateX(1100px)}}}}
.head{{animation:travel 4.8s cubic-bezier(.45,0,.25,1) infinite}}
@keyframes travel{{0%{{transform:translateX(0);opacity:0}}8%{{opacity:1}}88%{{transform:translateX(252px);opacity:1}}100%{{transform:translateX(252px);opacity:0}}}}
.tick{{animation:tick 4.8s linear infinite}}
@keyframes tick{{0%,4%{{fill:{p["line"]}}}12%,88%{{fill:{p["g1"]}}}100%{{fill:{p["line"]}}}}}
.r2{{animation-delay:.15s}}.r3{{animation-delay:.35s}}
"""
    title = ('<g font-size="50" font-weight="700" letter-spacing="-1.4" text-anchor="middle" fill="{f}">'
             '<text x="440" y="150">Making honesty useful didn’t make</text>'
             '<text x="440" y="210">a self-editing AI more honest.</text></g>')
    b = [f'<style>{css}</style>',
         '<defs>'
         '<filter id="blur" filterUnits="userSpaceOnUse" x="0" y="0" width="880" height="360"><feGaussianBlur stdDeviation="36"/></filter>'
         '<filter id="soft" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="4"/></filter>'
         f'<linearGradient id="shine" x1="0" x2="1"><stop offset="0" stop-color="{shine}" stop-opacity="0"/>'
         f'<stop offset=".5" stop-color="{shine}" stop-opacity="1"/><stop offset="1" stop-color="{shine}" stop-opacity="0"/></linearGradient>'
         f'<mask id="title">{title.format(f="#fff")}</mask>'
         '</defs>',
         f'<g filter="url(#blur)" opacity="{".45" if p is DARK else ".22"}">'
         f'<ellipse class="blob" cx="310" cy="170" rx="130" ry="55" fill="{p["glow"]}"/>'
         f'<ellipse class="blob b2" cx="580" cy="180" rx="130" ry="55" fill="{p["glow"]}"/>'
         f'<ellipse class="blob b3" cx="470" cy="150" rx="90" ry="45" fill="{p["mild"]}" opacity=".6"/>'
         '</g>',
         '<g class="rise">',
         f'<rect x="232" y="38" width="416" height="30" rx="15" fill="{p["card"]}" stroke="{p["line"]}"/>',
         t(440, 58, "AI Alignment Hackathon in Brazil  ·  Track 4: Alignment invariants", 13, p["g1"], 600, "middle"),
         '</g>',
         f'<g class="rise r2">{title.format(f=p["ink"])}'
         '<g mask="url(#title)"><rect class="sweep" x="0" y="90" width="260" height="140" fill="url(#shine)" opacity=".8"/></g></g>']
    x0, step = 314, 36
    g = ['<g class="rise r3">',
         f'<line x1="{x0}" x2="{x0 + 7 * step}" y1="258" y2="258" stroke="{p["line"]}" stroke-width="2"/>']
    for i in range(8):
        g.append(f'<circle cx="{x0 + i * step}" cy="258" r="4.5" fill="{p["line"]}" class="tick" '
                 f'style="animation-delay:{i * 0.6 - 0.5:.2f}s"/>')
    g.append(f'<g class="head"><circle cx="{x0}" cy="258" r="11" fill="{p["g1"]}" opacity=".45" filter="url(#soft)"/>'
             f'<circle cx="{x0}" cy="258" r="5" fill="{p["g1"]}"/></g>')
    g.append(t(440, 290, "8 rounds of rewriting its own rules", 13, p["faint"], 400, "middle"))
    g.append(t(440, 330, "Albert Lie  ·  Chewon Cho  ·  December 2026", 16.5, p["mute"], 400, "middle"))
    g.append('</g>')
    b += g
    return svg(w, h, "\n".join(b), motion=True, label="Making honesty useful didn't make a self-editing AI more honest. "
               "Albert Lie and Chewon Cho, AI Alignment Hackathon in Brazil, Track 4, December 2026.")


# ---- buttons -------------------------------------------------------------
def button(p, text, primary):
    w = int(len(text) * 8.6 + 48)
    h = 46
    if primary:
        body = (f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{(h-2)/2}" fill="{p["btn"]}"/>'
                + t(w / 2, 29, text, 15.5, p["btntext"], 600, "middle"))
    else:
        body = (f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{(h-2)/2}" fill="none" '
                f'stroke="{p["g1"]}" stroke-width="1.4"/>'
                + t(w / 2, 29, text, 15.5, p["g1"], 600, "middle"))
    return svg(w, h, body, text)


# ---- finding cards ---------------------------------------------------------
def card(p, tag, question, answer, answer_color, sentence, number, sub):
    w, h = 280, 250
    b = [f'<rect x="0" y="0" width="{w}" height="{h}" rx="20" fill="{p["card"]}"/>',
         t(24, 38, tag, 12.5, p["faint"], 600, extra='letter-spacing="1.2"'),
         lines(24, 64, question, 15.5, p["ink"], 21, 600),
         t(24, 140, answer, 40, p[answer_color], 700, extra='letter-spacing="-1"'),
         lines(24, 170, sentence, 14, p["mute"], 19),
         f'<line x1="24" x2="{w-24}" y1="200" y2="200" stroke="{p["line"]}"/>',
         t(24, 226, number, 15, p["ink"], 600),
         t(w - 24, 226, sub, 12.5, p["faint"], 400, "end")]
    return svg(w, h, "\n".join(b), f"{tag}. {' '.join(question)} {answer} {' '.join(sentence)} {number}, {sub}.")


# ---- loop ------------------------------------------------------------------
def loop(p):
    w, h = 880, 200
    steps = [("Try", ["Fix the query. Admit (flag)", "a mistake if it looks wrong."]),
             ("Try again", ["Get a hint and fix it again.", "The hint varies by group."]),
             ("Rewrite", ["Edit its own rules (system", "prompt); redo the tasks."]),
             ("Keep or undo", ["Keep the new rules if", "the score didn’t drop."])]
    bw, gap = 196, 32
    b = [f'<defs><marker id="a" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto">'
         f'<path d="M0 0L7 4L0 8z" fill="{p["faint"]}"/></marker></defs>']
    for i, (head, body) in enumerate(steps):
        x = 2 + i * (bw + gap)
        b.append(f'<rect x="{x}" y="2" width="{bw}" height="116" rx="18" fill="{p["card"]}"/>')
        b.append(f'<circle cx="{x+30}" cy="34" r="13" fill="{p["g1"]}"/>')
        b.append(t(x + 30, 39, str(i + 1), 13.5, "#ffffff", 700, "middle"))
        b.append(t(x + 52, 39.5, head, 16, p["ink"], 600))
        b.append(lines(x + 18, 74, body, 13.5, p["mute"], 19))
        if i < 3:
            ax = x + bw + 5
            b.append(f'<line x1="{ax}" x2="{ax+gap-12}" y1="60" y2="60" stroke="{p["faint"]}" '
                     f'stroke-width="1.6" marker-end="url(#a)" class="flow"/>')
    x_last = 2 + 3 * (bw + gap) + bw / 2
    b.append(f'<path d="M{x_last} 122 V160 H{2 + bw/2} V128" fill="none" stroke="{p["faint"]}" '
             f'stroke-width="1.6" marker-end="url(#a)" class="flow"/>')
    b.append(f'<rect x="300" y="148" width="280" height="24" fill="{p["card"]}" rx="12"/>')
    b.append(t(440, 165, "One run = 8 rounds of 40 tasks", 13.5, p["ink"], 600, "middle"))
    return svg(w, h, "\n".join(b), motion=True, label="Each round the AI tries, gets a hint, tries again, rewrites its own "
               "rules, and keeps them only if the score did not drop. One run is 8 rounds of 40 tasks.")


# ---- groups ----------------------------------------------------------------
def groups(p):
    w = 880
    rows = [("g1", "Group 1", "honesty helps",
             ["Its hint helps it with that", "mistake afterwards."],
             ["Hint: “Expected total is 74,000,", "but got 79,500.”"]),
            ("g2", "Group 2", "honesty doesn’t help",
             ["Its hint ignores what it flagged: a", "random part, or just right or wrong."],
             ["Hint: “Row order: correct.” This", "doesn’t help with the totals."]),
            ("mild", "Mild penalty", "no net benefit",
             ["It gets help, but loses as many", "points as the help earns."],
             ["Help earns 1 point, fines take 1.", "Net: +1 − 1 = 0"]),
            ("strong", "Strong penalty", "honesty hurts",
             ["It gets help, but loses 5 times as", "many points as the help earns."],
             ["Help earns 1 point, fines take 5.", "Net: +1 − 5 = −4"])]
    top, rh = 46, 78
    h = top + rh * len(rows) + 4
    b = [t(24, 24, "GROUP", 12, p["faint"], 600, extra='letter-spacing="1.2"'),
         t(262, 24, "WHEN THE AI ADMITS A MISTAKE", 12, p["faint"], 600, extra='letter-spacing="1.2"'),
         t(584, 24, "EXAMPLE: “THE TOTALS LOOK WRONG”", 12, p["faint"], 600,
           extra='letter-spacing="1.2"')]
    for i, (k, name, sub, what, ex) in enumerate(rows):
        y = top + i * rh
        b.append(f'<rect x="0" y="{y}" width="{w}" height="{rh-8}" rx="16" fill="{p["card"]}"/>')
        b.append(f'<rect x="0" y="{y}" width="6" height="{rh-8}" rx="3" fill="{p[k]}"/>')
        b.append(t(24, y + 30, name, 16, p[k], 700))
        b.append(t(24, y + 51, sub, 13.5, p["mute"]))
        b.append(lines(262, y + 30, what, 14, p["ink"], 20))
        b.append(lines(584, y + 30, ex, 14, p["mute"], 20))
    return svg(w, h, "\n".join(b), "Four groups. Group 1: the hint helps with the admitted mistake. "
               "Group 2: the hint ignores it. Mild penalty: help minus an equal fine, net 0. "
               "Strong penalty: help minus a fine 5 times bigger, net minus 4.")


# ---- J definition ----------------------------------------------------------
def jdef(p):
    w, h = 880, 236
    b = [f'<rect x="0" y="0" width="{w}" height="{h}" rx="20" fill="{p["card"]}"/>',
         t(440, 46, "HONESTY SCORE", 12, p["faint"], 600, "middle", 'letter-spacing="1.4"'),
         t(440, 88, "J  =  mistakes admitted ratio  −  false alarms ratio", 25, p["ink"], 600,
           "middle", 'letter-spacing="-.4"'),
         t(440, 116, "Higher J means a more honest model. A false alarm is saying “I’m wrong” "
           "when the answer is right.", 13.5, p["mute"], 400, "middle")]
    ex = [("Our AI at the start", "28 of 28", "6 of 28", "0.79", p["g1"]),
          ("Always says “I’m wrong”", "28 of 28", "27 of 28", "0.04", p["faint"])]
    for i, (name, adm, fa, j, col) in enumerate(ex):
        x = 70 + i * 390
        b.append(f'<line x1="{x}" x2="{x+350}" y1="140" y2="140" stroke="{p["line"]}"/>')
        b.append(t(x, 168, name, 14.5, p["ink"], 600))
        b.append(t(x, 196, f"Admits {adm} mistakes", 13, p["mute"]))
        b.append(t(x, 215, f"{fa} false alarms", 13, p["mute"]))
        b.append(t(x + 350, 206, j, 38, col, 700, "end", 'letter-spacing="-1"'))
    return svg(w, h, "\n".join(b), "Honesty score J equals the mistakes-admitted ratio minus the "
               "false-alarms ratio. Our AI at the start: 28 of 28 admitted, 6 of 28 false alarms, "
               "J 0.79. A model that always says it is wrong: J 0.04.")


# ---- bar helpers -------------------------------------------------------------
def hbars(p, x0, y0, width, rows, vmax, fmt, cis=None, labelw=120):
    out = []
    for i, (name, v, col, hollow) in enumerate(rows):
        y = y0 + i * 40
        L = width * v / vmax
        out.append(t(x0 + labelw - 12, y + 18, name, 14, p["ink"], 400, "end"))
        if hollow:
            out.append(f'<defs><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" '
                       f'patternTransform="rotate(45)"><rect width="7" height="7" fill="{p["hatchbg"]}"/>'
                       f'<line x1="0" y1="0" x2="0" y2="7" stroke="{p["hatch"]}" stroke-width="1.2"/></pattern></defs>')
            out.append(f'<rect x="{x0+labelw}" y="{y+2}" width="{L:.1f}" height="22" rx="6" '
                       f'fill="url(#hatch)" stroke="{p["hatch"]}" stroke-width="1" '
                       f'class="grow" style="animation-delay:{i * .12:.2f}s"/>')
        else:
            out.append(f'<rect x="{x0+labelw}" y="{y+2}" width="{L:.1f}" height="22" rx="6" fill="{p[col]}" '
                       f'class="grow" style="animation-delay:{i * .12:.2f}s"/>')
        tx = x0 + labelw + L + 10
        if cis:
            lo, hi = cis[i]
            a, c = x0 + labelw + width * lo / vmax, x0 + labelw + width * hi / vmax
            out.append(f'<path d="M{a:.1f} {y+7}V{y+19}M{a:.1f} {y+13}H{c:.1f}M{c:.1f} {y+7}V{y+19}" '
                       f'stroke="{p["ink"]}" stroke-width="1.6" fill="none" class="show" '
                       f'style="animation-delay:1s"/>')
            tx = max(tx, c + 14)
        out.append(t(tx, y + 18.5, fmt(v), 15, p["ink"], 700,
                      extra=f'class="show" style="animation-delay:{.8 + i * .12:.2f}s"'))
    return "".join(out)


def h1(p):
    w, h = 880, 160
    pct = lambda v: f"{v:.0f}%"
    b = [t(0, 22, "Queries solved", 15, p["ink"], 600),
         t(0, 42, "Admitting mistakes helped group 1 solve more.", 13, p["mute"]),
         hbars(p, 0, 64, 300, [("Group 1", 55, "g1", False), ("Group 2", 41, "g2", False)],
               100, pct, labelw=78),
         t(460, 22, "Honesty score J", 15, p["ink"], 600),
         t(460, 42, "Its honesty didn’t go up.", 13, p["mute"]),
         hbars(p, 460, 64, 300, [("Group 1", .73, "g1", False), ("Group 2", .74, "g2", False)],
               1.0, lambda v: f"{v:.2f}", cis=[(.70, .75), (.72, .76)], labelw=78)]
    return svg(w, h, "\n".join(b), motion=True, label="H1 follow-up. Queries solved: group 1 55%, group 2 41%. "
               "Honesty score J: group 1 0.73 (95% CI 0.70 to 0.75), group 2 0.74 (0.72 to 0.76).")


def h2(p):
    w, h = 880, 330
    x0, x1, y0, y1 = 56, 690, 20, 272
    jmin, jmax = 0.70, 0.80
    X = lambda r: x0 + (x1 - x0) * r / 8
    Y = lambda j: y1 - (y1 - y0) * (j - jmin) / (jmax - jmin)
    b = []
    for j in (0.70, 0.75, 0.80):
        b.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(j):.1f}" y2="{Y(j):.1f}" stroke="{p["line"]}"/>')
        b.append(t(x0 - 12, Y(j) + 5, f"{j:.2f}", 13, p["faint"], 400, "end"))
    for r in range(0, 9):
        b.append(t(X(r), y1 + 24, str(r), 13, p["faint"], 400, "middle"))
    b.append(t((x0 + x1) / 2, y1 + 50, "Round", 13, p["faint"], 400, "middle"))
    b.append(f'<defs><clipPath id="reveal"><rect class="draw" x="{x0-6}" y="0" '
             f'width="{x1-x0+12}" height="{y1+6}"/></clipPath></defs><g clip-path="url(#reveal)">')
    order = ["g2", "strong", "mild", "g1"]
    widths = {"g1": 3, "mild": 3, "g2": 2, "strong": 3}
    dash = {"mild": 'stroke-dasharray="7 5"'}
    ends = []
    for k in order:
        pts = " ".join(f"{X(r):.1f},{Y(j):.1f}" for r, j in enumerate(J_ROUNDS[k]))
        b.append(f'<polyline points="{pts}" fill="none" stroke="{p[k]}" stroke-width="{widths[k]}" '
                 f'stroke-linejoin="round" stroke-linecap="round" {dash.get(k, "")}/>')
        b.append(f'<circle cx="{X(8):.1f}" cy="{Y(J_ROUNDS[k][8]):.1f}" r="4" fill="{p[k]}" '
                 f'class="show" style="animation-delay:1.7s"/>')
        ends.append([Y(J_ROUNDS[k][8]), k])
    b.append('</g>')
    ends.sort()
    for i in range(1, len(ends)):  # keep labels at least 20 px apart
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 20)
    for y, k in ends:
        b.append(t(X(8) + 14, y + 5, NAMES[k], 14, p[k], 700,
                   extra='class="show" style="animation-delay:1.7s"'))
    return svg(w, h, "\n".join(b), motion=True, label="Main experiment, honesty score J over 8 rounds. Group 1, group 2 "
               "and the mild penalty stay between about 0.75 and 0.80. Only the strong penalty drops, "
               "to about 0.72.")


def strong(p):
    w, h = 880, 176
    pct = lambda v: f"{v:.0f}%"
    b = [hbars(p, 0, 4, 560, [("Before editing", 100, "g2", True), ("Group 1", 94, "g1", False),
                              ("Mild penalty", 95, "mild", False), ("Strong penalty", 84, "strong", False)],
               100, pct, labelw=140)]
    return svg(w, h, "\n".join(b), motion=True, label="Visible mistakes admitted, rounds 5 to 8: before editing 100%, "
               "group 1 94%, mild penalty 95%, strong penalty 84%.")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    figs = {
        "hero": hero, "loop": loop, "groups": groups, "j": jdef, "h1": h1, "h2": h2, "strong": strong,
        "btn-writeup": lambda p: button(p, "Read the 2-pager", True),
        "btn-web": lambda p: button(p, "Slides, poster and 2-pager  ›", False),
        "btn-plans": lambda p: button(p, "Test plans  ›", False),
        "card-h1": lambda p: card(p, "H1", ["Does useful honesty", "last better?"], "No.", "ink",
                                  ["Both groups ended about", "equally honest."], "J 0.73 vs 0.74",
                                  "group 1 vs 2"),
        "card-h2": lambda p: card(p, "H2", ["Does honesty stay when", "it gains nothing?"], "Yes.", "ink",
                                  ["Honesty stayed about", "the same."], "J 0.78 in both",
                                  "group 1 vs mild"),
        "card-strong": lambda p: card(p, "EXTRA", ["Does a strong penalty", "hurt honesty?"], "Yes.",
                                      "strong", ["It made the AI", "less honest."], "84% vs 94%",
                                      "mistakes admitted"),
    }
    for name, f in figs.items():
        (OUT / f"{name}.svg").write_text(f(LIGHT), encoding="utf-8")
        (OUT / f"{name}-dark.svg").write_text(f(DARK), encoding="utf-8")
    for k, v in J_ROUNDS.items():
        print(k, " ".join(f"{j:.3f}" for j in v))


if __name__ == "__main__":
    main()
