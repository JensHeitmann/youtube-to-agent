"""Write the README example pictures as small tiles, in a light and a dark version. GitHub
puts two tiles side by side on a wide screen and stacks them on a phone. Every step, score
and frame number drawn here is copied from the two worked examples in examples/, and every
request from docs/recipes.md.
Usage: make_examples.py <out dir>"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from make_diagram import FONT, MONO, THEMES

W, LEFT, RIGHT = 440, 24, 416
STATUS = {
    "light": {"weak": ("#9a6700", "#fff8c5"), "strong": ("#1a7f37", "#dafbe1"), "n/a": ("#59636e", "#eff2f5")},
    "dark": {"weak": ("#d29922", "#2e2610"), "strong": ("#3fb950", "#12261e"), "n/a": ("#9198a1", "#21262d")},
}

# examples/blender-modeling-basics/references/example.md, "What came back"
TABLE_STEPS = [
    ("Edit mode", "S3 0:17"), ("Select everything", "S7 0:23"), ("Scale the cube flat", "S5 3:31"),
    ("Loop cut, two each way", "S6 1:31"), ("Pick the four corner faces", "S5 4:04"),
    ("Extrude the legs", "S5 1:46"), ("Bevel the edges (optional)", "S7 0:23"),
]

# examples/animation-reviewer/EXAMPLE.md, "What the agent returned"
SCORES = [
    ("Timing & Rhythm", "weak"), ("Spacing", "weak"), ("Squash & Stretch", "weak"), ("Arcs", "weak"),
    ("Anticipation", "weak"), ("Drag & Follow Through", "weak"), ("Asymmetry", "weak"),
    ("Overlapping Action", "weak"), ("Secondary Action", "n/a"), ("Exaggeration", "n/a"),
    ("Consistency", "n/a"), ("Staging & Clarity", "strong"), ("Readability & Focus", "weak"),
]
FRAMES, FPS = 48, 24
# each beat: name, first frame, last frame
BEFORE = [("idle", 1, 11), ("rise", 11, 23), ("fall", 23, 35), ("freeze", 35, 48)]
AFTER = [("idle", 1, 11), ("rise", 11, 21), ("fall", 21, 27), ("hold, then settle", 27, 48)]
# her height at a frame: 0 floor, 1 crate, 2 top of the jump. The agent gave the beats, not the
# shape of the settle, so the dip after the three-frame hold is drawn only to show that she moves.
BEFORE_PATH = [(1, 0), (11, 0), (23, 2), (35, 1), (48, 1)]
AFTER_PATH = [(1, 0), (11, 0), (21, 2), (27, 1), (30, 1), (35, 0.6), (43, 1), (48, 1)]
FIX = ["Make the fall shorter than the rise.", "Hold the landing at least two or three frames.",
       "End on a settle, not a freeze."]

# docs/recipes.md: the request, and what the recipe says you can do after
ASKS = [
    ("cold-email", "Cold email", "Agent", ["Make me an agent that audits my cold emails."],
     ["Paste a draft. Get the one change most likely to raise", "replies, with the rewrite."]),
    ("script-writing", "Script writing", "Skill", ["Turn these screenwriting lectures into a skill."],
     ["Give it a premise. Get a beat outline in the method", "these teachers use."]),
    ("video-editing", "Video editing", "Skill", ["Make a skill from these editing tutorials."],
     ["Describe a talking-head clip. Get the cut list:", "where to cut, what to put on screen, how to pace it."]),
    ("hooks", "Short-form hooks", "Agent", ["Build a hook reviewer from this channel's", "videos about openings."],
     ["Paste your first three lines. Get a verdict and a fix."]),
]


def head(h: int, label: str, t: dict, extra: str = "") -> list[str]:
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" '
            f'aria-label="{escape(label)}">',
            f'<style>.h{{font:600 11px {FONT};fill:{t["muted"]};letter-spacing:.08em}}'
            f'.t{{font:600 17px {FONT};fill:{t["text"]}}}.s{{font:600 14px {FONT};fill:{t["text"]}}}'
            f'.b{{font:400 12.5px {FONT};fill:{t["muted"]}}}.q{{font:400 14px {FONT};fill:{t["text"]}}}'
            f'.k{{font:600 12px {MONO};fill:{t["accent"]}}}.p{{font:600 11px {MONO}}}'
            f'.f{{font:400 11px {MONO};fill:{t["muted"]}}}{extra}</style>',
            f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="12" fill="{t["card"]}" stroke="{t["line"]}"/>']


def title(o: list[str], label: str, text: str) -> None:
    o.append(f'<text class="h" x="{LEFT}" y="30">{escape(label)}</text>')
    o.append(f'<text class="t" x="{LEFT}" y="54">{escape(text)}</text>')


def steps(t: dict) -> str:
    """The seven steps the modeling skill gave for a table, each with the lesson and minute."""
    h = 293
    o = head(h, "The seven steps the skill gave for a four-legged table, each tagged with a lesson and a minute", t)
    title(o, "SKILL · FROM 8 BLENDER LESSONS, 22 MIN", "Asked for a four-legged table")
    for i, (step, tag) in enumerate(TABLE_STEPS):
        y = 84 + i * 25
        o.append(f'<rect x="{LEFT}" y="{y - 15}" width="22" height="20" rx="6" fill="{t["chip"]}"/>')
        o.append(f'<text class="k" x="{LEFT + 11}" y="{y}" text-anchor="middle">{i + 1}</text>')
        o.append(f'<text class="s" x="58" y="{y}">{escape(step)}</text>')
        o.append(f'<text class="k" x="{RIGHT}" y="{y}" text-anchor="end">[{tag}]</text>')
    for j, line in enumerate(["Each tag is the lesson and the minute the step came from.",
                              "Where the lessons were silent, the answer said so."]):
        o.append(f'<text class="b" x="{LEFT}" y="{h - 35 + j * 17}">{line}</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def scorecard(t: dict, status: dict) -> str:
    """The thirteen lines the review agent scored for one shot."""
    h = 440
    o = head(h, "The review agent's scorecard for a jump shot: nine lines weak, three with nothing to judge, "
                "one strong", t)
    title(o, "AGENT · FROM 2 ANIMATION VIDEOS, 37 MIN", "Asked to review a jump, described in words")
    for i, (name, state) in enumerate(SCORES):
        y = 88 + i * 26
        ink, back = status[state]
        o.append(f'<text class="f" x="{LEFT + 14}" y="{y}" text-anchor="end">{i + 1}</text>')
        o.append(f'<text class="s" x="50" y="{y}">{escape(name)}</text>')
        o.append(f'<rect x="{RIGHT - 54}" y="{y - 15}" width="54" height="20" rx="10" fill="{back}"/>')
        o.append(f'<text class="p" x="{RIGHT - 27}" y="{y - 1}" text-anchor="middle" fill="{ink}">{state}</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def at(frame: float) -> float:
    return LEFT + (frame - 1) * (RIGHT - LEFT) / (FRAMES - 1)


def fix(t: dict) -> str:
    """The one fix the agent asked for first: the shot's height over its 48 frames, before and
    after, with a dot that plays both at the shot's real speed."""
    h = 440
    blocks = (("da", "Before", BEFORE, BEFORE_PATH, 84),
              ("db", "After, the agent's starting point", AFTER, AFTER_PATH, 214))
    loop = (FRAMES - 1) / FPS + 1                                 # seconds: the shot, then a rest

    def drop(hi: float) -> float:
        """How far below the top of its strip a height is drawn."""
        return 54 - 20 * hi if hi <= 1 else 34 - 22 * (hi - 1)

    css = ""
    for key, _, _, path, _ in blocks:
        frames = "".join(f'{(f - 1) / FPS / loop * 100:.2f}%{{transform:translate({at(f) - LEFT:.1f}px,'
                         f'{drop(hi) - drop(0):.1f}px)}}' for f, hi in path)
        css += (f'@keyframes {key}{{{frames}100%{{transform:translate({RIGHT - LEFT}px,{drop(1) - drop(0):.1f}px)}}}}'
                f'.{key}{{animation:{key} {loop:.3f}s linear infinite}}')
    css += "@media (prefers-reduced-motion:reduce){.da,.db{animation:none}}"
    o = head(h, "The one fix the agent asked for first, the timing. Before, the rise and the fall take the same "
                "time and the shot ends frozen. After, the fall is shorter, the landing is held and the shot "
                "ends on a settle", t, css)
    title(o, "THE AGENT'S VERDICT · ONE FIX FIRST", "Fix the timing")
    for key, label, beats, path, top in blocks:
        o.append(f'<text class="s" x="{LEFT}" y="{top}">{escape(label)}</text>')
        o.append(f'<text class="f" x="{RIGHT}" y="{top + drop(1) - 6:.0f}" text-anchor="end">on the crate</text>')
        points = " ".join(f"{at(f):.1f},{top + drop(hi):.1f}" for f, hi in path)
        o.append(f'<polyline points="{points}" fill="none" stroke="{t["accent"]}" stroke-width="2" '
                 f'stroke-linejoin="round" stroke-linecap="round"/>')
        o.append(f'<circle class="{key}" cx="{LEFT}" cy="{top + drop(0):.0f}" r="5" fill="{t["accent"]}" '
                 f'stroke="{t["card"]}" stroke-width="2"/>')
        bar = top + 62
        for name, a, b in beats:
            x1, x2 = at(a), at(b)
            moving = name in ("rise", "fall")
            o.append(f'<rect x="{x1 + 1:.1f}" y="{bar}" width="{x2 - x1 - 2:.1f}" height="26" rx="6" '
                     f'fill="{t["chip"] if moving else t["band"]}" stroke="{t["accent"] if moving else t["line"]}"/>')
            o.append(f'<text class="{"k" if moving else "f"}" x="{(x1 + x2) / 2:.1f}" y="{bar + 17}" '
                     f'text-anchor="middle">{name}</text>')
            o.append(f'<text class="f" x="{x1 + 1:.1f}" y="{bar + 40}">{a}</text>')
        o.append(f'<text class="f" x="{RIGHT}" y="{bar + 40}" text-anchor="end">{FRAMES}</text>')
    for j, line in enumerate(FIX):
        o.append(f'<text class="q" x="{LEFT}" y="{346 + j * 20}">{escape(line)}</text>')
    o.append(f'<text class="k" x="{LEFT}" y="{h - 22}">[S1 5:06] [S1 5:42] [S2 2:14]</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def ask(name: str, kind: str, say: list[str], then: list[str], t: dict) -> str:
    """One more thing to ask for: the words to say, and what you can do with the result."""
    h = 220
    o = head(h, f"{name}, as {'an agent' if kind == 'Agent' else 'a skill'}. Say: {' '.join(say)} "
                f"Then: {' '.join(then)}", t)
    o.append(f'<text class="t" x="{LEFT}" y="40">{escape(name)}</text>')
    o.append(f'<rect x="{RIGHT - 60}" y="22" width="60" height="24" rx="12" fill="{t["chip"]}"/>')
    o.append(f'<text class="k" x="{RIGHT - 30}" y="38" text-anchor="middle">{kind}</text>')
    for label, lines, y in (("SAY, WITH YOUR VIDEO LINKS", say, 72), ("THEN", then, 118 + 20 * len(say))):
        o.append(f'<text class="h" x="{LEFT}" y="{y}">{label}</text>')
        for j, line in enumerate(lines):
            o.append(f'<text class="q" x="{LEFT}" y="{y + 20 + j * 20}">{escape(line)}</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def main() -> None:
    out = Path(sys.argv[1])
    for theme_name, theme in THEMES.items():
        tiles = [("steps", steps(theme)), ("scorecard", scorecard(theme, STATUS[theme_name])), ("fix", fix(theme))]
        tiles += [(f"ask-{slug}", ask(name, kind, say, then, theme)) for slug, name, kind, say, then in ASKS]
        for stem, svg in tiles:
            path = out / f"example-{stem}-{theme_name}.svg"
            path.write_text(svg, encoding="utf-8")
            print(path)


if __name__ == "__main__":
    main()
