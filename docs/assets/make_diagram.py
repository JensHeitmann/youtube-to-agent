"""Write the README pipeline diagram in a light and a dark version. Usage: make_diagram.py <out dir>"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

THEMES = {
    "light": {"card": "#f6f8fa", "line": "#d0d7de", "text": "#1f2328", "muted": "#59636e", "accent": "#0969da",
              "chip": "#ddf4ff", "band": "#ffffff"},
    "dark": {"card": "#161b22", "line": "#30363d", "text": "#e6edf3", "muted": "#9198a1", "accent": "#4493f8",
             "chip": "#121d2f", "band": "#0d1117"},
}
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

STEPS = [
    ("1", "Links", ["One video, a playlist", "or a whole channel"]),
    ("2", "Corpus", ["Captions first, local", "Whisper when there are", "none, frames for screens"]),
    ("3", "Notes", ["Every video read in full,", "every line tagged with", "its source and minute"]),
    ("4", "Core", ["What the sources agree", "on, where they differ,", "what they leave out"]),
    ("5", "Build", ["You pick: a skill,", "an agent, or both"]),
]
PROOF = [
    ("check", ["Every quote word for word.", "Every citation resolves.", "Nothing copied wholesale."]),
    ("cold test", ["A fresh agent runs the", "finished file with nothing", "else, and the gaps get closed."]),
    ("install", ["Into your coding agent,", "with read-only tools", "unless you say otherwise."]),
]

W, H = 1200, 430
CARD_W, CARD_H, GAP, LEFT, TOP = 200, 150, 40, 20, 24


def build(t: dict) -> str:
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
         f'aria-label="How youtube-to-agent works: links, corpus, notes, core, build, then check, cold test and install">',
         f'<style>.t{{font:600 17px {FONT};fill:{t["text"]}}}.b{{font:400 13px {FONT};fill:{t["muted"]}}}'
         f'.n{{font:600 12px {MONO};fill:{t["accent"]}}}.k{{font:600 13px {MONO};fill:{t["accent"]}}}'
         f'.h{{font:600 12px {FONT};fill:{t["muted"]};letter-spacing:.08em}}</style>']
    for i, (num, title, lines) in enumerate(STEPS):
        x = LEFT + i * (CARD_W + GAP)
        o.append(f'<rect x="{x}" y="{TOP}" width="{CARD_W}" height="{CARD_H}" rx="12" fill="{t["card"]}" '
                 f'stroke="{t["line"]}"/>')
        o.append(f'<rect x="{x + 18}" y="{TOP + 18}" width="26" height="22" rx="6" fill="{t["chip"]}"/>')
        o.append(f'<text class="n" x="{x + 31}" y="{TOP + 33}" text-anchor="middle">{num}</text>')
        o.append(f'<text class="t" x="{x + 54}" y="{TOP + 35}">{escape(title)}</text>')
        for j, line in enumerate(lines):
            o.append(f'<text class="b" x="{x + 18}" y="{TOP + 70 + j * 20}">{escape(line)}</text>')
        if i < len(STEPS) - 1:
            ax, ay = x + CARD_W + 8, TOP + CARD_H / 2
            o.append(f'<path d="M{ax} {ay} H{ax + GAP - 18}" stroke="{t["accent"]}" stroke-width="1.6" fill="none"/>')
            o.append(f'<path d="M{ax + GAP - 23} {ay - 5} L{ax + GAP - 16} {ay} L{ax + GAP - 23} {ay + 5}" '
                     f'stroke="{t["accent"]}" stroke-width="1.6" fill="none" stroke-linecap="round" '
                     f'stroke-linejoin="round"/>')
    # the proof band
    by = TOP + CARD_H + 56
    bh = 164
    last_mid = LEFT + 4 * (CARD_W + GAP) + CARD_W / 2
    o.append(f'<path d="M{last_mid} {TOP + CARD_H + 8} V{by - 12}" stroke="{t["accent"]}" stroke-width="1.6" fill="none"/>')
    o.append(f'<path d="M{last_mid - 5} {by - 17} L{last_mid} {by - 10} L{last_mid + 5} {by - 17}" stroke="{t["accent"]}" '
             f'stroke-width="1.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    o.append(f'<rect x="{LEFT}" y="{by}" width="{W - 2 * LEFT}" height="{bh}" rx="12" fill="{t["band"]}" '
             f'stroke="{t["line"]}" stroke-dasharray="5 5"/>')
    o.append(f'<text class="h" x="{LEFT + 22}" y="{by + 30}">THEN IT PROVES THE BUILD</text>')
    col = (W - 2 * LEFT - 44) / 3
    for i, (name, lines) in enumerate(PROOF):
        x = LEFT + 22 + i * col
        o.append(f'<text class="k" x="{x}" y="{by + 64}">{escape(name)}</text>')
        for j, line in enumerate(lines):
            o.append(f'<text class="b" x="{x}" y="{by + 88 + j * 20}">{escape(line)}</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        (out / f"pipeline-{name}.svg").write_text(build(theme), encoding="utf-8")
        print(out / f"pipeline-{name}.svg")


if __name__ == "__main__":
    main()
