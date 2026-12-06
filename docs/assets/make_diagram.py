"""Write the README diagrams. Each sits on its own white panel, so one version reads in GitHub's
light and dark themes alike. Usage: make_diagram.py <out dir> [--accent blue|red]"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

PAPER = {"page": "#ffffff", "edge": "#d0d7de", "card": "#f6f8fa", "line": "#818b98", "text": "#1f2328",
         "muted": "#32383f", "band": "#ffffff", "bar": "#afb8c1", "ok": "#1a7f37"}
ACCENTS = {   # GitHub's own blue, or the red of the play button in the title
    "blue": ("#0969da", "#ddf4ff"),
    "red": ("#d1242f", "#ffebe9"),
}
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
W = 1200


def head(t: dict, h: int, label: str) -> list[str]:
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" '
            f'aria-label="{escape(label)}">',
            f'<style>.t{{font:600 18px {FONT};fill:{t["text"]}}}.b{{font:400 15px {FONT};fill:{t["muted"]}}}'
            f'.s{{font:600 15px {FONT};fill:{t["text"]}}}.n{{font:600 13px {MONO};fill:{t["accent"]}}}'
            f'.k{{font:600 14px {MONO};fill:{t["accent"]}}}.f{{font:600 15px {MONO};fill:{t["text"]}}}'
            f'.h{{font:600 13px {FONT};fill:{t["muted"]};letter-spacing:.08em}}'
            f'.ok{{font:700 15px {MONO};fill:{t["ok"]}}}</style>',
            f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="16" fill="{t["page"]}" stroke="{t["edge"]}"/>']


def card(t, x, y, w, h, dashed=False, fill=None):
    dash = ' stroke-dasharray="5 5"' if dashed else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill or t["card"]}" stroke="{t["line"]}"{dash}/>'


def chip(t, x, y, text, cls="n", pad=8, h=22):
    w = len(text) * (7.9 if cls == "n" else 8.6) + 2 * pad
    return (f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{h}" rx="6" fill="{t["chip"]}"/>'
            f'<text class="{cls}" x="{x + w / 2:.0f}" y="{y + h / 2 + 4.5:.0f}" text-anchor="middle">{escape(text)}</text>'), w


def arrow_h(t, x1, x2, y):
    return (f'<path d="M{x1} {y} H{x2 - 2}" stroke="{t["accent"]}" stroke-width="1.6" fill="none"/>'
            f'<path d="M{x2 - 7} {y - 5} L{x2} {y} L{x2 - 7} {y + 5}" stroke="{t["accent"]}" stroke-width="1.6" '
            f'fill="none" stroke-linecap="round" stroke-linejoin="round"/>')


def arrow_v(t, x, y1, y2):
    return (f'<path d="M{x} {y1} V{y2 - 2}" stroke="{t["accent"]}" stroke-width="1.6" fill="none"/>'
            f'<path d="M{x - 5} {y2 - 7} L{x} {y2} L{x + 5} {y2 - 7}" stroke="{t["accent"]}" stroke-width="1.6" '
            f'fill="none" stroke-linecap="round" stroke-linejoin="round"/>')


def bars(t, x, y, widths, gap=14, h=6):
    return [f'<rect x="{x}" y="{y + i * gap}" width="{w}" height="{h}" rx="3" fill="{t["bar"]}"/>'
            for i, w in enumerate(widths)]


def text(cls, x, y, s, anchor=None):
    a = f' text-anchor="{anchor}"' if anchor else ""
    return f'<text class="{cls}" x="{x}" y="{y}"{a}>{escape(s)}</text>'


# ---- 1. How it works

STEPS = [
    ("1", "Links", ["One video, a playlist", "or a whole channel"]),
    ("2", "Corpus", ["Captions first, local", "Whisper when there are", "none, frames for screens"]),
    ("3", "Notes", ["Every video read in full,", "every line tagged with", "its source and minute"]),
    ("4", "Core", ["What the sources agree", "on, where they differ,", "what they leave out"]),
    ("5", "Build", ["A skill, an agent or", "both, in one house style"]),
]
PROOF = [
    ("check", ["Every quote word for word.", "Every tag points at a real", "minute. Nothing copied whole."]),
    ("cold test", ["A fresh agent runs a real", "task with only the build.", "Every gap it hits gets fixed."]),
    ("install", ["Into Claude Code, with", "read-only tools unless", "you say otherwise."]),
]


def pipeline(t: dict) -> str:
    h, cw, ch, gap, left, top = 430, 200, 150, 40, 20, 24
    o = head(t, h, "How youtube-to-agent works: links, corpus, notes, core, build, then check, cold test and install")
    for i, (num, title, lines) in enumerate(STEPS):
        x = left + i * (cw + gap)
        o.append(card(t, x, top, cw, ch))
        o.append(chip(t, x + 18, top + 18, num)[0])
        o.append(text("t", x + 56, top + 35, title))
        o += [text("b", x + 18, top + 70 + j * 20, line) for j, line in enumerate(lines)]
        if i < len(STEPS) - 1:
            o.append(arrow_h(t, x + cw + 8, x + cw + gap - 8, top + ch / 2))
    by, bh = top + ch + 56, 164
    mid = left + 4 * (cw + gap) + cw / 2
    o.append(arrow_v(t, mid, top + ch + 8, by - 8))
    o.append(card(t, left, by, W - 2 * left, bh, dashed=True, fill=t["band"]))
    o.append(text("h", left + 22, by + 30, "THEN IT PROVES THE BUILD"))
    col = (W - 2 * left - 44) / 3
    for i, (name, lines) in enumerate(PROOF):
        x = left + 22 + i * col
        o.append(text("k", x, by + 64, name))
        o += [text("b", x, by + 88 + j * 20, line) for j, line in enumerate(lines)]
    return "\n".join(o + ["</svg>"]) + "\n"


# ---- 2. What a build looks like

SKILL_ROWS = [
    ("description", "Fires on the words you would type"),
    ("the job", "What it makes, in the teachers' own word"),
    ("1. 2. 3.", "Their steps, in their order, each ending on Done when"),
    ("rules", "What to do and the mistakes to watch for"),
    ("reply", "The same shape every run, ending in Next and Status"),
    ("references/", "The full cited core, the sources, a test run"),
]
AGENT_ROWS = [
    ("role", "The job title, and what this seat catches"),
    ("prime directive", "The one rule the teachers keep coming back to"),
    ("first move", "The same opening every time it gets work"),
    ("standard", "How it scores the work, in order of leverage"),
    ("report", "One fix with the rewrite, then Next and Status"),
    ("hand-off", "What it is handed and who acts on its report"),
]


def build(t: dict) -> str:
    h, top, left, gap = 610, 20, 20, 40
    cw = (W - 2 * left - gap) / 2
    o = head(t, h, "What a build looks like. A skill: description, the job, numbered steps that each end on Done when, "
                   "rules, a fixed reply, references. An agent: role, prime directive, first move, standard, report, "
                   "hand-off. Ask for both and the skill makes the work, the agent reviews it, and one fix goes back.")
    for i, (file, kind, sub, rows) in enumerate((("SKILL.md", "Skill", "A playbook your AI follows", SKILL_ROWS),
                                                ("AGENT.md", "Agent", "An expert you hand work to", AGENT_ROWS))):
        x = left + i * (cw + gap)
        o.append(card(t, x, top, cw, 372))
        o.append(text("t", x + 24, top + 38, kind))
        o.append(text("b", x + 24 + len(kind) * 10.5 + 10, top + 38, sub))
        o.append(text("k", x + cw - 24, top + 38, file, anchor="end"))
        o.append(f'<path d="M{x + 24} {top + 58} H{x + cw - 24}" stroke="{t["line"]}"/>')
        for j, (name, desc) in enumerate(rows):
            y = top + 76 + j * 48
            c, _ = chip(t, x + 24, y, name)
            o.append(c)
            o.append(text("b", x + 186, y + 16, desc))
    # the "both" band: three steps in a loop
    by, bh = top + 372 + 46, 150
    o.append(card(t, left, by, W - 2 * left, bh, dashed=True, fill=t["band"]))
    o.append(text("h", left + 22, by + 30, "ASK FOR BOTH"))
    steps = [("The skill", "makes the work"), ("The agent", "reviews it against its standard"),
             ("One fix", "goes back to the skill")]
    pw, pg = 300, 70
    px0 = (W - 3 * pw - 2 * pg) / 2
    py, ph = by + 48, 58
    for k, (a, b) in enumerate(steps):
        px = px0 + k * (pw + pg)
        o.append(card(t, px, py, pw, ph))
        o.append(text("s", px + pw / 2, py + 25, a, anchor="middle"))
        o.append(text("b", px + pw / 2, py + 44, b, anchor="middle"))
        if k < 2:
            o.append(arrow_h(t, px + pw + 10, px + pw + pg - 10, py + ph / 2))
    lx1, lx2, ly = px0 + 2 * (pw + pg) + pw / 2, px0 + pw / 2, py + ph + 22
    o.append(f'<path d="M{lx1} {py + ph + 4} V{ly} H{lx2} V{py + ph + 6}" stroke="{t["accent"]}" '
             f'stroke-width="1.6" fill="none" stroke-dasharray="4 4"/>')
    o.append(f'<path d="M{lx2 - 5} {py + ph + 11} L{lx2} {py + ph + 4} L{lx2 + 5} {py + ph + 11}" '
             f'stroke="{t["accent"]}" stroke-width="1.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    return "\n".join(o + ["</svg>"]) + "\n"


# ---- 3. Every rule has a receipt

def trail(t: dict) -> str:
    h, top, left, gap = 250, 20, 20, 36
    cw = (W - 2 * left - 3 * gap) / 4
    o = head(t, h, "Every rule has a receipt. A rule in the build carries a tag like S2 4:12. SOURCES.md says S2 is "
                   "the second video, with its link. The transcript has the same words at 4:12. Check confirms it, and the skill installs only a build that passes.")
    heads = [("1", "A rule in the build"), ("2", "SOURCES.md"), ("3", "The transcript"), ("4", "check")]
    for i, (num, title) in enumerate(heads):
        x = left + i * (cw + gap)
        o.append(card(t, x, top, cw, 210))
        o.append(chip(t, x + 18, top + 18, num)[0])
        o.append(text("t", x + 56, top + 35, title))
        if i < 3:
            o.append(arrow_h(t, x + cw + 6, x + cw + gap - 6, top + 105))
    x0 = left
    o += bars(t, x0 + 18, top + 68, [cw - 36])
    o.append(text("s", x0 + 18, top + 104, "Name the problem before"))
    o.append(text("s", x0 + 18, top + 126, "the fix."))
    o.append(chip(t, x0 + 84, top + 110, "[S2 4:12]")[0])
    o += bars(t, x0 + 18, top + 150, [cw - 90])
    o.append(text("b", x0 + 18, top + 178, "Every step, rule and number"))
    o.append(text("b", x0 + 18, top + 197, "is tagged"))
    x1 = left + (cw + gap)
    for r in range(3):
        y = top + 66 + r * 30
        key = f"S{r + 1}"
        if r == 1:
            o.append(f'<rect x="{x1 + 12}" y="{y - 4}" width="{cw - 24}" height="26" rx="6" fill="{t["chip"]}"/>')
        o.append(text("n" if r == 1 else "b", x1 + 22, y + 13, key))
        o += bars(t, x1 + 56, y + 6, [cw - 130])
        px, py = x1 + cw - 40, y + 2   # a small play button: the video behind the key
        o.append(f'<path d="M{px} {py} L{px + 12} {py + 7} L{px} {py + 14} Z" fill="{t["accent"]}"/>')
    o.append(text("b", x1 + 18, top + 197, "Each key is one video, linked"))
    x2 = left + 2 * (cw + gap)
    o.append(text("b", x2 + 22, top + 79, "3:58"))
    o += bars(t, x2 + 66, top + 72, [cw - 100])
    o.append(f'<rect x="{x2 + 12}" y="{top + 92}" width="{cw - 24}" height="50" rx="6" fill="{t["chip"]}"/>')
    o.append(text("n", x2 + 22, top + 112, "4:12"))
    o.append(text("s", x2 + 66, top + 112, "so name the problem"))
    o.append(text("s", x2 + 66, top + 132, "before the fix"))
    o.append(text("b", x2 + 22, top + 165, "4:31"))
    o += bars(t, x2 + 66, top + 158, [cw - 100])
    o.append(text("b", x2 + 18, top + 197, "Fetched to your own machine"))
    x3 = left + 3 * (cw + gap)
    o.append(text("ok", x3 + 18, top + 84, "PASSED"))
    o.append(text("b", x3 + 18, top + 112, "Quotes match word for word."))
    o.append(text("b", x3 + 18, top + 132, "Tags point at a real minute."))
    o.append(text("b", x3 + 18, top + 152, "No long passage copied."))
    o.append(text("b", x3 + 18, top + 197, "Only a passing build is installed"))
    return "\n".join(o + ["</svg>"]) + "\n"


def main() -> None:
    args = sys.argv[1:]
    accent = "blue"
    if "--accent" in args:
        i = args.index("--accent")
        accent = args[i + 1]
        del args[i:i + 2]
    out = Path(args[0])
    out.mkdir(parents=True, exist_ok=True)
    t = dict(PAPER, accent=ACCENTS[accent][0], chip=ACCENTS[accent][1])
    for stem, draw in (("pipeline", pipeline), ("build", build), ("trail", trail)):
        path = out / f"{stem}.svg"
        path.write_text(draw(t), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    main()
