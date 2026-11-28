"""Write the README role pictures: the rotating "Turn YouTube into ..." line and one card per role.
Usage: make_roles.py <out dir>"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from make_diagram import FONT, MONO

RED = "#ff2a1c"

# ---------------------------------------------------------------- the rotating line
LEAD = "Turn YouTube into"
WHEEL = ["an SEO expert", "a social media manager", "an SDR", "a media buyer",
         "a recruiter", "a copywriter", "a video editor", "a support rep", "a 3D artist", "an animation director"]
WHEEL_W, WHEEL_H, HOLD = 840, 168, 2.2                      # each role stays this many seconds
INKS = {"light": "#1f2328", "dark": "#f0f6fc"}


def wheel(ink: str) -> str:
    total = HOLD * len(WHEEL)
    slot = 100 / len(WHEEL)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WHEEL_W} {WHEEL_H}" width="{WHEEL_W}" '
         f'height="{WHEEL_H}" role="img" aria-label="{escape(LEAD)} {escape(", ".join(WHEEL))}">',
         f'<style>text{{font:800 58px {FONT};text-anchor:middle;letter-spacing:-.02em}}.l{{fill:{ink}}}'
         f'.r{{fill:{RED};opacity:0;animation:turn {total:g}s infinite}}'
         f'@keyframes turn{{0%{{opacity:0;transform:translateY(22px)}}{slot * .14:.2f}%{{opacity:1;transform:none}}'
         f'{slot * .88:.2f}%{{opacity:1;transform:none}}{slot:.2f}%{{opacity:0;transform:translateY(-22px)}}'
         f'100%{{opacity:0}}}}'
         f'@media (prefers-reduced-motion:reduce){{.r{{animation:none}}.f{{opacity:1}}}}</style>',
         f'<text class="l" x="{WHEEL_W / 2:g}" y="66">{escape(LEAD)}</text>']
    for n, role in enumerate(WHEEL):
        o.append(f'<text class="{"r" if n else "r f"}" x="{WHEEL_W / 2:g}" y="138" '
                 f'style="animation-delay:{n * HOLD:g}s">{escape(role)}</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


# ---------------------------------------------------------------- the role cards
W, H = 440, 216
CARD, EDGE, RULE, INK, DIM = "#12141a", "#2a2e3a", "#232733", "#ffffff", "#9aa3b2"

# each icon is drawn in a 44 by 44 box with a white 2.4 stroke
ICONS = {
    "seo": '<circle cx="20" cy="20" r="8.500"/><path d="M26.500 26.500L34 34"/>',
    "social": '<path d="M22 33.500s-11.500-6.700-11.500-14.500a6.200 6.200 0 0 1 11.500-3.200A6.200 6.200 0 0 1 33.500 19c0 7.800-11.500 14.500-11.500 14.500z"/>',
    "sdr": '<rect x="9" y="13" width="26" height="18" rx="3"/><path d="M10 15l12 9 12-9"/>',
    "ads": '<path d="M10 19v6h5l10 6.500V12.500L15 19z"/><path d="M29.500 17.500a6 6 0 0 1 0 9"/>',
    "recruit": '<circle cx="18" cy="16" r="5.500"/><path d="M8.500 34a9.500 9.500 0 0 1 19 0"/><path d="M32 13v9M27.500 17.500h9"/>',
    "copy": '<path d="M11 33l2.500-9L27 10.500l6.500 6.500L20 30.500z"/><path d="M23.500 14l6.500 6.500"/>',
    "edit": '<circle cx="14" cy="29" r="4"/><circle cx="30" cy="29" r="4"/><path d="M17 26L31 10M27 26L13 10"/>',
    "support": '<path d="M11.500 25v-3.500a10.500 10.500 0 0 1 21 0V25"/><rect x="8.500" y="23" width="6" height="9" rx="2.500"/>'
               '<rect x="29.500" y="23" width="6" height="9" rx="2.500"/><path d="M32.500 32v1a4 4 0 0 1-4 4H24"/>',
}

# slug, icon, role, what to train it on, three jobs of the week, what you get
ROLES = [
    ("seo-expert", "seo", "SEO Expert", "site audit walkthroughs and keyword research",
     ["Picks the keywords worth a new page", "Writes a content brief for each writer", "Flags pages that slipped in rankings"],
     "A ranked fix list for the week"),
    ("social-media-manager", "social", "Social Media Manager", "hook breakdowns and content calendar builds",
     ["Plans next week's posting calendar", "Rewrites each hook for every platform", "Reads last week's posts for the winners"],
     "A full week of posts, ready to go"),
    ("sales-development-rep", "sdr", "Sales Development Rep", "cold call role-plays and outbound teardowns",
     ["Researches each account before outreach", "Drafts the three-touch email sequence", "Preps call openers and objection replies"],
     "A call list with talk tracks"),
    ("media-buyer", "ads", "Media Buyer", "ad account audits and campaign build-alongs",
     ["Audits the ad account for wasted spend", "Plans the next round of creative tests", "Picks which ads to cut and to scale"],
     "A test plan with budget calls"),
    ("recruiter", "recruit", "Recruiter", "sourcing tutorials and interview frameworks",
     ["Writes job posts that name the real work", "Screens resumes against the scorecard", "Builds the question set for each round"],
     "A shortlist with screening notes"),
    ("copywriter", "copy", "Copywriter", "sales page breakdowns and email critiques",
     ["Writes five headlines per page", "Drafts the weekly email to your list", "Rewrites the ad that is losing"],
     "Three angles ready to test"),
    ("video-editor", "edit", "Video Editor", "editing tutorials and pacing breakdowns",
     ["Picks the best take of every line", "Marks where b-roll and captions go", "Finds the short clips in a long video"],
     "A timestamped cut list per video"),
    ("customer-support-rep", "support", "Customer Support Rep", "help desk walkthroughs and ticket teardowns",
     ["Answers tickets in your house tone", "Turns repeat questions into help docs", "Escalates the tickets a human must see"],
     "Reply drafts for the whole queue"),
]


def card(icon: str, name: str, source: str, jobs: list[str], get: str) -> str:
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
         f'aria-label="{escape(name)}. Train it on {escape(source)}. {escape(". ".join(jobs))}. '
         f'You get: {escape(get)}">',
         f'<style>.t{{font:700 21px {FONT};fill:{INK}}}.s{{font:400 13px {FONT};fill:{DIM}}}'
         f'.j{{font:500 14.5px {FONT};fill:{INK}}}.g{{font:700 14.5px {FONT};fill:{INK}}}'
         f'.k{{font:700 10.5px {MONO};fill:{DIM};letter-spacing:.1em}}</style>',
         f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="14" fill="{CARD}" stroke="{EDGE}"/>',
         f'<rect x="22" y="20" width="44" height="44" rx="12" fill="{RED}"/>',
         f'<g transform="translate(22 20)" fill="none" stroke="{INK}" stroke-width="2.4" stroke-linecap="round" '
         f'stroke-linejoin="round">{ICONS[icon]}</g>',
         f'<text class="t" x="80" y="38">{escape(name)}</text>',
         f'<text class="k" x="80" y="58">AI AGENT</text>',
         f'<text class="s" x="22" y="88">Train it on {escape(source)}</text>',
         f'<path d="M22 102H{W - 22}" stroke="{RULE}"/>']
    for n, job in enumerate(jobs):
        y = 126 + n * 23
        o.append(f'<path d="M23 {y - 5}l4 4 8-9" fill="none" stroke="{RED}" stroke-width="2.4" stroke-linecap="round" '
                 f'stroke-linejoin="round"/>')
        o.append(f'<text class="j" x="46" y="{y}">{escape(job)}</text>')
    o.append(f'<text class="k" x="22" y="{H - 17}">YOU GET</text>')
    o.append(f'<text class="g" x="88" y="{H - 16}">{escape(get)}</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def main() -> None:
    out = Path(sys.argv[1])
    for theme, ink in INKS.items():
        path = out / f"roles-{theme}.svg"
        path.write_text(wheel(ink), encoding="utf-8")
        print(path)
    for slug, icon, name, source, jobs, get in ROLES:
        path = out / f"role-{slug}.svg"
        path.write_text(card(icon, name, source, jobs, get), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    main()
