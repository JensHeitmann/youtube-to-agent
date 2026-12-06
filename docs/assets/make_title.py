"""Write the README title in a light and a dark version: a red play button and the name, both drawn
with ASCII characters. The drawings are the two text files next to this script.

The play button turns once in 3D, then rests facing front. It is modelled as a solid token: the
front face is logo.txt, the back face is the same shape in plain red, and a red edge joins them. Each frame is
lit, projected with perspective and drawn back onto the character grid, so every frame is still
ASCII. Facing front it is exactly logo.txt. Readers who ask for reduced motion see it still.
Usage: make_title.py <out dir>"""
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

THEMES = {"light": {"ink": "#1f2328", "shade": "#afb8c1"}, "dark": {"ink": "#e6edf3", "shade": "#484f58"}}
RED, WHITE, EDGE = "#ff0000", "#ffffff", "#b30000"
FONT = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
SIZE, CELL_W, CELL_H, PAD = 10, 6, 9, 12      # font size, one cell across and down, margin
DROP_COLS, DROP_ROWS = 1, 1                   # where the shade falls: right and down
GAP = 5                                       # empty columns between the button and the name

FRAMES, SPIN, CYCLE = 40, 1.6, 5.0            # frames in one turn, seconds turning, seconds per loop
DEPTH, CAMERA, SUB = 14.0, 1200.0, 3           # token thickness and camera distance in pixels, samples per cell side
LIGHT = (-0.35, -0.45, 1.0)                   # from the upper left, in front
RAMP = ".:-+###"                              # dark to bright: the face stays # until it turns well away
GRAZE = 0.15                                  # a face turned further than this from the viewer is not drawn
MARK_LIT = 0.3                                # the white arrow keeps its > shape down to this much light


def shade(rows: list[str]) -> list[str]:
    """A second drawing behind the first: a dot wherever a shape would cast a shadow
    onto empty space."""
    width = max(map(len, rows)) + DROP_COLS
    grid = [row.ljust(width) for row in rows] + [" " * width] * DROP_ROWS
    out = []
    for r, row in enumerate(grid):
        line = ""
        for c, ch in enumerate(row):
            above = grid[r - DROP_ROWS][c - DROP_COLS] if r >= DROP_ROWS and c >= DROP_COLS else " "
            line += ":" if ch == " " and above != " " else " "
        out.append(line.rstrip())
    return out


def layer(rows: list[str], colour: str, col0: int = 0) -> str:
    """One <text> per run of characters. textLength pins every run to the grid whatever
    monospace font the reader's system has."""
    out = []
    for r, row in enumerate(rows):
        start = len(row) - len(row.lstrip())
        text = row.strip()
        if text:
            out.append(f'<text x="{PAD + (col0 + start) * CELL_W}" y="{PAD + r * CELL_H + CELL_H - 2}" '
                       f'textLength="{len(text) * CELL_W}" lengthAdjust="spacingAndGlyphs" '
                       f'fill="{colour}" xml:space="preserve">{escape(text)}</text>')
    return "\n".join(out)


def only(rows: list[str], keep) -> list[str]:
    return ["".join(ch if keep(ch) else " " for ch in row).rstrip() for row in rows]


# ---- the turning button

def _unit(v):
    n = math.sqrt(sum(a * a for a in v)) or 1.0
    return tuple(a / n for a in v)


def samples(logo: list[str]):
    """Points on the token: (x, y, z, normal, material), centred on the button."""
    rows = len(logo)
    cols = max(map(len, logo))
    grid = [row.ljust(cols) for row in logo]
    cx, cy = cols * CELL_W / 2, rows * CELL_H / 2

    def filled(r, c):
        return 0 <= r < rows and 0 <= c < cols and grid[r][c] != " "

    pts = []
    for r in range(rows):
        for c in range(cols):
            ch = grid[r][c]
            if ch == " ":
                continue
            side = _unit((float(not filled(r, c + 1)) - float(not filled(r, c - 1)),
                          float(not filled(r + 1, c)) - float(not filled(r - 1, c)), 0.0))
            if side == (0.0, 0.0, 0.0):
                side = _unit(((c + 0.5) * CELL_W - cx, (r + 0.5) * CELL_H - cy, 0.0))
            face = "mark" if ch == ">" else "face"
            for i in range(SUB):
                for j in range(SUB):
                    x = (c + (i + 0.5) / SUB) * CELL_W - cx
                    y = (r + (j + 0.5) / SUB) * CELL_H - cy
                    pts.append((x, y, DEPTH / 2, (0.0, 0.0, 1.0), face))
                    pts.append((x, y, -DEPTH / 2, (0.0, 0.0, -1.0), "face"))
                    for k in range(1, 6):
                        pts.append((x, y, DEPTH / 2 - DEPTH * k / 6, side, "edge"))
    return pts, cx, cy


def frame(pts, cx, cy, angle: float, rows: int, cols: int, margin: int):
    """The token turned by `angle` radians about its upright axis, drawn onto the character grid.
    Returns (chars, colours), each a list of strings `margin` cells wider on every side."""
    cos, sin = math.cos(angle), math.sin(angle)
    light = _unit(LIGHT)
    front = light[2]
    h, w = rows + 2 * margin, cols + 2 * margin
    depth = [[-1e9] * w for _ in range(h)]
    chars = [[" "] * w for _ in range(h)]
    paint = [[" "] * w for _ in range(h)]
    for x, y, z, n, mat in pts:
        xr, zr = x * cos + z * sin, -x * sin + z * cos
        f = CAMERA / (CAMERA - zr + DEPTH / 2)      # the front face sits at scale 1 when facing front
        col = math.floor((cx + xr * f) / CELL_W) + margin
        row = math.floor((cy + y * f) / CELL_H) + margin
        nx, nz = n[0] * cos + n[2] * sin, -n[0] * sin + n[2] * cos
        if mat != "edge" and nz < GRAZE:   # a face seen almost edge-on leaves only faint dots: show the edge
            continue
        if not (0 <= row < h and 0 <= col < w) or zr <= depth[row][col]:
            continue
        lit = max(0.0, (nx * light[0] + n[1] * light[1] + nz * light[2]) / front)
        depth[row][col] = zr
        if mat == "mark":
            chars[row][col], paint[row][col] = (">" if lit > MARK_LIT else ":"), "w"
        else:
            step = min(len(RAMP) - 1, int(round(lit * (len(RAMP) - 1))))
            chars[row][col] = RAMP[max(step, 1 if mat == "edge" else 2)]   # a face never fades below "-"
            paint[row][col] = "r" if mat == "face" else "e"
    return ["".join(r) for r in chars], ["".join(r) for r in paint]


def glyphs(chars: list[str], paint: list[str], code: str, colour: str, col0: int, row0: int) -> list[str]:
    """One <text> per row and colour, every character placed on its own grid cell."""
    out = []
    for r, (line, tint) in enumerate(zip(chars, paint)):
        cells = [(c, ch) for c, ch in enumerate(line) if ch != " " and tint[c] == code]
        if cells:
            xs = " ".join(str(PAD + (col0 + c) * CELL_W) for c, _ in cells)
            text = "".join(ch for _, ch in cells)
            out.append(f'<text x="{xs}" y="{PAD + (row0 + r) * CELL_H + CELL_H - 2}" fill="{colour}">'
                       f'{escape(text)}</text>')
    return out


def ease(t: float) -> float:
    return (1 - math.cos(math.pi * t)) / 2


def button(logo: list[str], theme: dict) -> list[str]:
    rows, cols, margin = len(logo), max(map(len, logo)), 2
    pts, cx, cy = samples(logo)
    still = [row.ljust(cols) for row in logo]
    dt = SPIN / FRAMES
    groups = []
    for k in range(FRAMES):
        chars, paint = frame(pts, cx, cy, 2 * math.pi * ease(k / FRAMES), rows, cols, margin)
        if k == 0:   # facing front, the turn must land on the drawing itself
            inner = [line[margin:margin + cols] for line in chars[margin:margin + rows]]
            outer = chars[:margin] + chars[margin + rows:] + [line[:margin] + line[margin + cols:] for line in chars]
            assert inner == still and not "".join(outer).strip(), "the front frame is not logo.txt"
        shadow = shade(chars)
        parts = glyphs(shadow, [s.replace(":", "s") for s in shadow], "s", theme["shade"], -margin, -margin)
        parts += glyphs(chars, paint, "e", EDGE, -margin, -margin)
        parts += glyphs(chars, paint, "r", RED, -margin, -margin)
        parts += glyphs(chars, paint, "w", WHITE, -margin, -margin)
        wait = CYCLE - SPIN + k * dt   # the page opens on the resting button; the first turn comes after a rest
        css = f'class="f{" f0" if k == 0 else ""}" style="animation-delay:{wait:.2f}s"'
        groups.append(f'<g {css}>\n' + "\n".join(parts) + "\n</g>")
    show, rest = 100 * dt / CYCLE, 100 * SPIN / CYCLE
    style = (f"<style>.f{{visibility:hidden;animation:turn {CYCLE}s steps(1,end) infinite}}"
             f".f0{{visibility:visible;animation-name:rest}}"
             f"@keyframes turn{{0%{{visibility:visible}}{show:.3f}%{{visibility:hidden}}100%{{visibility:hidden}}}}"
             f"@keyframes rest{{0%{{visibility:visible}}{show:.3f}%{{visibility:hidden}}"
             f"{rest:.3f}%{{visibility:visible}}100%{{visibility:visible}}}}"
             f"@media (prefers-reduced-motion:reduce){{.f{{animation:none;visibility:hidden}}"
             f".f0{{visibility:visible}}}}</style>")
    return [style] + groups


def build(logo: list[str], name: list[str], theme: dict) -> str:
    wide = max(map(len, logo))
    words = [" " * (wide + GAP) + row for row in name]
    whole = [(" " * (wide + GAP) + n).rstrip() for n in name]
    width = (max(map(len, whole)) + DROP_COLS) * CELL_W + 2 * PAD
    height = (len(whole) + DROP_ROWS) * CELL_H + 2 * PAD
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
            f'height="{height}" role="img" aria-label="YouTube to Agent">\n'
            f'<title>YouTube to Agent</title>\n'
            f'<g font-family="{FONT}" font-size="{SIZE}" font-weight="700" xml:space="preserve">\n'
            + "\n".join(button(logo, theme)) + "\n"
            + layer(shade(words), theme["shade"]) + "\n" + layer(words, theme["ink"])
            + '\n</g>\n</svg>\n')


def read(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").rstrip("\n").split("\n")


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else here
    for theme_name, theme in THEMES.items():
        (out / f"title-{theme_name}.svg").write_text(
            build(read(here / "logo.txt"), read(here / "title.txt"), theme), encoding="utf-8")
        print(out / f"title-{theme_name}.svg")
